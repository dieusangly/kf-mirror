"""Build or reproduce the dated, private T4 handoff from independent T1 and T3 files."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from importlib.metadata import version
from pathlib import Path

import common as c
from generate import SETTINGS
from verify import file_hash, inventory

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.training.replay_plan import replay_plan

PILOT = c.INPUT.parents[2] / "artifacts/reasoning-foundry/tax-law-pilot-3"
T1 = PILOT / "20261228-t1-sources-001"
T3 = PILOT / "20261228-t3-export-001"
T4 = PILOT / "20261228-t4-training-001"
T3_PIN = "7eec49238c9c1f96790a19079373e2bc32812a913dd75a39a3a8f1115c7a5428"
RUNTIME = T1 / "imports/runtime"
ARCHIVE = "pilot3-t4.tar"
TOOLS = ("audit.py", "common.py", "generate.py", "train.py", "verify.py", "run.sh", "requirements.txt", "runtime.lock")


def replay():
    c.checked(T3 / "SHA256SUMS", T3_PIN)
    subprocess.run(["sha256sum", "--quiet", "-c", "SHA256SUMS"], cwd=T3, check=True)
    with replay_plan(3):
        subprocess.run([sys.executable, "-B", "verify_t3.py"], cwd=T3, check=True)
    subprocess.run(["sha256sum", "--quiet", "-c", "../tools.sha256"], cwd=RUNTIME / "tools", check=True)
    selection = c.read_json(T1 / "imports/selection/selection.json")
    generation = c.read_json(RUNTIME / "generation.json")
    c.require(selection["checkpoint"] == "1e-4/epoch-2" and selection["adapter_sha256"] == c.A_HASH
              == generation["models"][selection["checkpoint"]], "Wrong T1 selection")
    c.require(selection["settings_sha256"] == c.digest(generation["settings"])
              and generation["settings"] == {**SETTINGS, "source_sha256": generation["settings"]["source_sha256"]},
              "Changed decoding")
    c.checked(c.INPUT / "requirements.txt", file_hash(RUNTIME / "tools/requirements.txt"))
    c.checked(c.INPUT / "runtime.lock", file_hash(RUNTIME / "runtime.txt"))
    return selection


def sources():
    return {
        **{name: c.INPUT / name for name in TOOLS},
        **{f"{split}.jsonl": T3 / f"{split}.jsonl" for split in c.SPLITS},
        **{f"pins/{name}": T1 / "pins" / name for name in c.FILES},
        **{f"a/{name}": RUNTIME / "checkpoints/1e-4/epoch-2" / name for name in c.ADAPTER_FILES},
    }


def check_rows(inputs):
    manifest = c.read_json(T3 / "manifest.json")
    libraries = {name: version(name) for name in manifest["libraries"]}
    c.require(libraries == manifest["libraries"], "Wrong tokenizer libraries")
    coverage = c.read_json(T3 / "coverage.json")["splits"]
    pins = {row["jsonl_line_sha256"]: row for row in manifest["rows"]}
    c.require(len(pins) == 675, "Wrong number of unique rows")
    chat = c.Chat(inputs / "pins")
    data = c.load_splits(inputs, chat)
    summary = {}
    seen = set()
    for split, examples in data.items():
        sizes = []
        for line, ex in zip(c.rows(inputs, split), examples, strict=True):
            key = c.sha(line)
            row = pins[key]
            seen.add(key)
            counts = c.counts(ex)
            sizes.append(counts)
            c.require(row["eligible"] and not row["open_holds"] and row["tokens"] == counts
                      and row["prompt_tokens_sha256"] == c.digest(ex["input_ids"][:counts["prompt"]]),
                      "Changed qualification, prompt or token counts")
        stats = {}
        for key in sizes[0]:
            values = [item[key] for item in sizes]
            stats[key] = dict(min=min(values), max=max(values), sum=sum(values))
        c.require(stats == coverage[split]["tokens"], "Coverage mismatch")
        summary[split] = dict(rows=len(sizes), sha256=c.SPLITS[split][0], tokens=stats)
        if split != "validation":
            n, epochs = len(sizes), len(c.EPOCHS)
            c.require(n % c.ACCUMULATION == 0, "Partial accumulation")
            summary[split].update(updates_per_epoch=n // c.ACCUMULATION, updates=epochs * n // c.ACCUMULATION,
                                  order_sha256=[c.digest(c.order(n, e)) for e in c.EPOCHS],
                                  input_tokens=epochs * stats["full"]["sum"],
                                  supervised_tokens=epochs * stats["target_with_end"]["sum"])
    c.require(seen == set(pins), "Missing qualified row")
    return summary, libraries


def write_archive(archive, inputs, members):
    """Write the allowlisted inputs in deterministic order for byte-exact replay."""
    with tarfile.open(archive, "x", format=tarfile.USTAR_FORMAT) as tar:
        for name in sorted(members):
            path = inputs / name
            info = tarfile.TarInfo("input/" + name)
            info.size, info.mode = path.stat().st_size, 0o600
            with path.open("rb") as stream:
                tar.addfile(info, stream)


def build(root, selection):
    inputs = root / "input"
    source_files = sources()
    for name, source in source_files.items():
        target = inputs / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        c.checked(target, file_hash(source))
    c.require(c.adapter_hash(inputs / "a") == selection["adapter_sha256"], "Trial A mismatch")
    summary, libraries = check_rows(inputs)
    (inputs / "SHA256SUMS").write_text(inventory(inputs, source_files))
    members = [*source_files, "SHA256SUMS"]
    archive = root / ARCHIVE
    write_archive(archive, inputs, members)
    with tarfile.open(archive) as tar:
        c.require(tar.getnames() == ["input/" + name for name in sorted(members)], "Unexpected upload contents")
        for member in tar:
            c.require(member.isfile() and tar.extractfile(member).read() == (root / member.name).read_bytes(),
                      "Archive mismatch")
    evidence = dict(
        stage="T4 local preparation", status="pass", date="2026-12-28",
        private_replay=True, t3_inventory=T3_PIN, evaluator="aggregate only",
        t3_manifest_sha256=file_hash(T3 / "manifest.json"), t1_inventory=file_hash(T1 / "SHA256SUMS"),
        archived_tool_pins=file_hash(RUNTIME / "tools.sha256"), selection=selection,
        training=c.TRAINING, generation=SETTINGS, settings_sha256=c.digest(SETTINGS),
        splits=summary, libraries=libraries, limit=c.LIMIT, truncation=False,
        rows_checked=975, unique_rows=675, byte_prefix_rows=300, prefix_tokens_verified=True,
        prompt_separator_padding_ignore_index=-100, complete_answer_and_end_id=c.END,
        input_inventory=file_hash(inputs / "SHA256SUMS"), archive_sha256=file_hash(archive),
        pending=["GPU smoke", "training", "validation scoring", "300 answers", "verification", "grading"],
    )
    (root / "checks.json").write_text(json.dumps(evidence, indent=2) + "\n")
    files = [ARCHIVE, "checks.json", *("input/" + name for name in members)]
    (root / "SHA256SUMS").write_text(inventory(root, files))


def private_tree(root):
    files = {}
    for path in [root, *root.rglob("*")]:
        mode = path.stat().st_mode & 0o777
        c.require(not path.is_symlink() and mode == (0o700 if path.is_dir() else 0o600), "Not private")
        if not path.is_dir():
            c.require(path.is_file() and path.stat().st_nlink == 1, "Invalid file")
            files[str(path.relative_to(root))] = file_hash(path)
    return files


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="Create once, refusing overwrite")
    args = parser.parse_args()
    c.require(T4.exists() != args.build, "Use --build only for a new handoff")
    selection = replay()
    with tempfile.TemporaryDirectory(dir=PILOT) as scratch:
        temp = Path(scratch) / "handoff"
        build(temp, selection)
        expected = private_tree(temp)
        if args.build:
            temp.rename(T4)
        c.require(private_tree(T4) == expected, "Handoff failed byte-exact replay")
        print("PASS:", ARCHIVE, expected[ARCHIVE], "inventory", expected["SHA256SUMS"])
