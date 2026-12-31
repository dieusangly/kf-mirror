"""Rebuild the D upload from repository tools and private Pilot 4 inputs, then verify the handoff."""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from importlib.metadata import version
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import common as c
from generate import SETTINGS
from verify import ARCHIVE as RETURN, file_hash, inventory

REPO = TOOLS.parents[2]
sys.path.insert(0, str(REPO))
from scripts.training.replay_plan import replay_plan

PILOT = REPO / "artifacts/reasoning-foundry/tax-law-pilot-4"
T1 = PILOT / "20261229-t1-migration-001"
T2 = PILOT / "20261229-t2-explanations-001"
T3 = PILOT / "20261229-t3-export-001"
T4 = PILOT / "20261229-t4-preparation-001"
REPLAY_RECORD = TOOLS / "training_plan.md"
PINS = {
    T1: "84b08cb2787a40e3203f5382b231bfa7c4c1379ae4597a590dbfdd2c86d8a3f5",
    T2: "51fe24f06d06c6278aedc1118b7cddae81dc4b4d06ae85c549930f4fd96adcd8",
    T3: "4718d9bcaa4b9670dbe06035fbd8c9735b198565301eccdb99a543f24af74d4c",
}
ARCHIVE = "pilot4-t4.tar"
SCRIPTS = {"audit.py", "common.py", "generate.py", "train.py", "verify.py", "run.sh"}
DEPS = {"requirements.txt", "runtime.lock"}
MEMBERS = SCRIPTS | DEPS | {"train-d.jsonl", "validation.jsonl", "pins/tokenizer.json",
                           "pins/chat_template.jinja", "SHA256SUMS"}


def write_archive(archive, inputs, members):
    """Write the allowlisted inputs in deterministic order for byte-exact replay."""
    with tarfile.open(archive, "x", format=tarfile.USTAR_FORMAT) as tar:
        for name in sorted(members):
            path = inputs / name
            info = tarfile.TarInfo("input/" + name)
            info.size, info.mode = path.stat().st_size, 0o600
            with path.open("rb") as stream:
                tar.addfile(info, stream)


def private_tree(root):
    files = {}
    for path in [root, *root.rglob("*")]:
        mode = path.stat().st_mode & 0o777
        c.require(not path.is_symlink() and mode == (0o700 if path.is_dir() else 0o600), "Not private")
        if not path.is_dir():
            c.require(path.is_file() and path.stat().st_nlink == 1, "Invalid file")
            files[str(path.relative_to(root))] = file_hash(path)
    return files


def section(path, title):
    _, heading, body = path.read_text().partition(f"\n## {title}\n")
    assert heading, f"Missing '{title}' section in {path}"
    return body.split("\n## ", 1)[0]


def replay():
    status = section(REPLAY_RECORD, "Status")
    inventory_pin = file_hash(T4 / "SHA256SUMS")
    assert f"`{inventory_pin}`" in status, "Unrecognized T4 inventory"
    subprocess.run(["sha256sum", "--strict", "--quiet", "-c", "SHA256SUMS"], cwd=T4, check=True)
    for folder, pin in PINS.items():
        assert folder.resolve() == folder and f"`{pin}`" in status
        c.checked(folder / "SHA256SUMS", pin)
        gate = c.read_json(folder / "gate.json")
        assert gate["status"] in ("pass", "passed") and not gate.get("holds")
    subprocess.run(["sha256sum", "--strict", "--quiet", "-c", "SHA256SUMS"], cwd=T3, check=True)
    with replay_plan(4):
        result = subprocess.check_output([sys.executable, "-IB", str(T3 / "qualify.py")], text=True)
    header, body = result.split("\n", 1)
    assert header == "Inventory SHA-256 " + PINS[T3] and json.loads(body) == gate
    manifest = c.read_json(T3 / "manifest.json")
    assert manifest["trial"] == "D" and not manifest["holds"]
    assert gate["manifest_sha256"] == file_hash(T3 / "manifest.json")
    assert gate["rights_section_sha256"] == manifest["rights"]["sha256"]
    return manifest


def functions(path):
    return {f.name: ast.dump(f) for f in ast.parse(path.read_bytes()).body if isinstance(f, ast.FunctionDef)}


def runtime(m):
    t1 = {line[66:]: line[:64] for line in (T1 / "SHA256SUMS").read_text().splitlines()}
    paths = ({"tools/" + n for n in SCRIPTS | DEPS | {"prepare.py", "test_pilot.py"}}
             | {"tokenizer/" + n for n in c.FILES} | {"pins.json", "run-details-example.txt"})
    for name in paths:
        path = T1 / "runtime" / name
        assert path.resolve() == path
        c.checked(path, t1["runtime/" + name])
    pins = c.read_json(T1 / "runtime/pins.json")
    assert c.digest(pins["settings"]) == pins["settings_sha256"]
    assert SETTINGS == {**pins["settings"], "source_sha256": SETTINGS["source_sha256"]}
    assert m["student"] == dict(model=c.MODEL, revision=c.REVISION, file_sha256=c.FILES)
    assert pins["runtime_lock_sha256"] == file_hash(TOOLS / "runtime.lock")
    for n in DEPS:
        c.checked(TOOLS / n, t1["runtime/tools/" + n])
    c.checked(T4 / "run-details-example.txt", t1["runtime/run-details-example.txt"])
    assert {k: version(k) for k in m["libraries"]} == m["libraries"]
    assert c.TRIALS == {"D": "train-d"} and c.EPOCHS == (1, 2) and c.LR == 1e-4
    assert (c.SEED, c.ACCUMULATION, c.LIMIT, c.END) == (3407, 2, 4096, 248046)
    for name, keep in {
        "train.py": ["targets", "measure", "forward", "score", "fresh_trial", "train_epoch"],
        "common.py": ["batch", "order", "adapter_hash", "load_base"],
        "generate.py": ["generate_batch", "answer", "run"],
    }.items():
        old, new = functions(T1 / "runtime/tools" / name), functions(TOOLS / name)
        assert all(old[k] == new[k] for k in keep)
    for name in SCRIPTS:
        src = (TOOLS / name).read_text()
        assert not re.search(r"train-[abc]|A_HASH|references\.json|pilot3|sealed-evaluation|['\"]([ABC]|base|a)['\"]", src)
        if name.endswith(".py"):
            compile(src, name, "exec")
    subprocess.run(["bash", "-n", TOOLS / "run.sh"], check=True)
    return {n: t1["runtime/" + n] for n in sorted(paths)}


def check_rows(m, inputs):
    v = m["validation"]
    assert v["path"] == f"../{T1.name}/validation/validation.jsonl"
    assert m["files"] == {"train-d.jsonl": c.SPLITS["train-d"][0]}
    assert c.SPLITS == {"train-d": (m["files"]["train-d.jsonl"], 300), "validation": (v["sha256"], 75)}
    assert (T1 / "validation/validation.jsonl").read_bytes() == (inputs / "validation.jsonl").read_bytes()
    assert (T3 / "train-d.jsonl").read_bytes() == (inputs / "train-d.jsonl").read_bytes()
    data = c.load_splits(inputs, c.Chat(inputs / "pins"))
    stats = {}
    seen = set()
    for split, records in (("train-d", m["rows"]), ("validation", v["rows"])):
        examples = data[split]
        for n, (line, ex, pin) in enumerate(zip(c.rows(inputs, split), examples, records, strict=True), 1):
            ids, labels, start = ex["input_ids"], ex["labels"], ex["prompt_length"]
            assert pin["n"] == n and pin["jsonl_line_sha256"] == c.sha(line)
            assert pin["prompt_sha256"] == c.digest(json.loads(line)["prompt"]) not in seen
            seen.add(pin["prompt_sha256"])
            assert pin["prompt_ids_sha256"] == c.digest(ids[:start])
            assert pin["input_ids_sha256"] == c.digest(ids) and pin["labels_sha256"] == c.digest(labels)
            assert pin["tokens"] == c.counts(ex) and len(ids) <= 4096 and start + 4096 <= 16384
            if split == "train-d":
                assert pin["status"] == "qualified"
        lengths = [len(ex["input_ids"]) for ex in examples]
        shortest, longest = min(lengths), max(lengths)
        stats[split] = dict(
            rows=len(records), sha256=c.SPLITS[split][0], total=c.totals(examples),
            min_full=shortest, max_full=longest,
            extremes_one_based=[lengths.index(shortest) + 1, len(lengths) - lengths[::-1].index(longest)],
            max_prompt=max(ex["prompt_length"] for ex in examples),
        )
    assert len(seen) == 375
    return stats


def build(root):
    inputs = root / "input"
    sources = {
        **{name: TOOLS / name for name in SCRIPTS | DEPS},
        **{f"pins/{name}": T1 / "runtime/tokenizer" / name for name in c.FILES},
        "train-d.jsonl": T3 / "train-d.jsonl",
        "validation.jsonl": T1 / "validation/validation.jsonl",
    }
    assert set(sources) == MEMBERS - {"SHA256SUMS"}
    for name, source in sources.items():
        assert source.resolve() == source and source.is_file()
        dest = inputs / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    (inputs / "SHA256SUMS").write_text(inventory(inputs, sources))
    write_archive(root / ARCHIVE, inputs, MEMBERS)
    return inputs


def archive_check(root):
    inputs = root / "input"
    assert private_tree(inputs) == private_tree(T4 / "input")
    assert (root / ARCHIVE).read_bytes() == (T4 / ARCHIVE).read_bytes(), "Upload changed"
    with tarfile.open(root / ARCHIVE, "r:") as tar:
        assert tar.getnames() == ["input/" + name for name in sorted(MEMBERS)]
        for item in tar:
            assert item.isfile() and item.mode == 0o600 and not item.linkname
            assert tar.extractfile(item).read() == (root / item.name).read_bytes()
    return file_hash(root / ARCHIVE)


def runbook_check(pin):
    text = section(TOOLS / "gpu_runbook.md", "T4 training and validation")
    blocks = re.findall(r"```bash\n(.*?)```", text, re.S)
    assert len(blocks) == 4
    for block in blocks:
        subprocess.run(["bash", "-n"], input=block, text=True, check=True)
    assert "pilots/tax-law/pilot-4/prepare.py" in blocks[0] and "run-details.txt" in blocks[0]
    assert f"{pin}  {ARCHIVE}" in blocks[2] and "bash input/run.sh train" in blocks[2]
    assert "bash input/run.sh validation" in text and "TRAIN" in text and "CONTINUE" in text
    assert RETURN in blocks[3] and "--download" in blocks[3] and "--sha256" in blocks[3]
    assert "results/SHA256SUMS" in blocks[3] and "Terminate" in text and "Total USD" in text


def main():
    os.umask(0o077)
    if not __debug__ or not sys.dont_write_bytecode or sys.version_info[:2] != (3, 12):
        raise SystemExit("Use Python 3.12 -IB with assertions enabled")
    if sys.argv[1:]:
        raise SystemExit("Replay takes no arguments")
    manifest = replay()
    report = c.read_json(T4 / "checks.json")
    assert report["status"] == "passed" and not report["holds"]
    assert runtime(manifest) == report["t1_runtime_sources"]
    assert c.digest(c.TRAINING) == c.digest(report["training"])
    assert SETTINGS == report["generation"]
    with tempfile.TemporaryDirectory(dir=PILOT) as scratch:
        root = Path(scratch)
        inputs = build(root)
        assert check_rows(manifest, inputs) == report["splits"]
        pin = archive_check(root)
        assert pin == report["archive_sha256"]
        assert file_hash(inputs / "SHA256SUMS") == report["input_inventory_sha256"]
    runbook_check(pin)
    subprocess.run([sys.executable, "-IB", TOOLS / "test_pilot.py", "-v"], check=True)
    print("PASS", ARCHIVE, pin, "T4 inventory", file_hash(T4 / "SHA256SUMS"))


if __name__ == "__main__":
    main()
