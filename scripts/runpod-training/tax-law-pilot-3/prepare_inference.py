"""Evaluator only. Build once under seal or replay the private T5 handoff."""

import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import common as c
import generate as g
import inference as t5
from prepare import PILOT, T3, T3_PIN, T4, private_tree, write_archive

EVAL = PILOT / "20261228-t4-evaluation-001"
T4_PIN = "84e7ec012ce6d8079115eb17d72d3b37140f781592395588f370d5306281ec5f"
INPUT = T4 / "input"
RUN = PILOT / "20261228-t5-inference-001"
SEALED = "sealed-evaluation"
ARCHIVE = "pilot3-t5.tar"


def check_inventory(folder, pin):
    c.checked(folder / "SHA256SUMS", pin)
    subprocess.run(["sha256sum", "--strict", "--quiet", "-c", "SHA256SUMS"], cwd=folder, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def gate():
    check_inventory(EVAL, T4_PIN)
    subprocess.run([sys.executable, "-B", str(EVAL / "replay.py")], check=True, stdout=subprocess.DEVNULL)
    pins = c.read_json(EVAL / "pins.json")
    c.require(pins["models"] == t5.MODELS and c.digest([c.MODEL, c.REVISION]) == pins["models"]["base"]
              and pins["settings"] == g.SETTINGS and c.digest(g.SETTINGS) == pins["settings_sha256"] == t5.SETTINGS_SHA
              and pins["runtime_lock_sha256"] == t5.file_hash(INPUT / "runtime.lock") == t5.LOCK_SHA,
              "Comparison freeze mismatch")
    for name in ("common.py", "generate.py", "audit.py", "requirements.txt"):
        c.checked(c.INPUT / name, t5.file_hash(INPUT / name))
    c.Chat(INPUT / "pins")
    for model in "ABC":
        pin = pins["adapters"][model]
        path = PILOT / pin["directory"]
        expected = INPUT / "a" if model == "A" else (
            PILOT / "20261228-t4-validation-001/results/checkpoints" / model / "epoch-2")
        c.require(path == expected and pin["sha256"] == c.adapter_hash(path) == t5.MODELS[model]
                  and pin["files"] == {n: t5.file_hash(path / n) for n in c.ADAPTER_FILES}, "Adapter mismatch")
    print("PASS — T4 replay and comparison pins. Opening the sealed evaluator.", flush=True)
    return pins


def user_message(entry):
    # Reconstruct the qualified question context, facts and admitted passages by allowlist.
    case = entry["case"]
    d = case["input"]
    editions = entry["editions"]
    c.require(case["split"] == "test" and d["access"] == "listed_originals_only"
              and set(d["sources"]) == set(editions) and d["scope"] == "Fiscalité française · " + case["sujet"]
              and d["assessment_date"] == "2024-12-31" and d["facts"] and entry["excerpts"]
              and all(f["origin"] == "synthetic" for f in d["facts"]), "Invalid question or evidence")
    facts = "\n".join(f"[{f['id']}] {f['text']}" for f in d["facts"])
    passages = "\n\n".join(f"[{k}] {editions[x['source']]['edition']} — {x['excerpt']}"
                            for k, x in entry["excerpts"].items())
    text = "\n\n".join([d["scope"], "Date de référence : 2024-12-31", "Faits\n" + facts,
                        "Extraits de référence\n" + passages, d["task"],
                        "Citez les identifiants des faits et des extraits utilisés."])
    return [{"role": "user", "content": text}]


def qualified():
    check_inventory(T3, T3_PIN)
    summary = c.read_json(T3 / "evaluator-summary.json")
    root = T3 / SEALED
    check_inventory(root, summary["sealed_inventory_sha256"])
    subprocess.run([sys.executable, "-B", "seal.py"], cwd=root, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    lines = c.checked(root / "test.jsonl", summary["test_sha256"]).splitlines(keepends=True)
    entries = c.read_json(root / "test.packet.json")["cases"]
    rows = c.read_json(root / "manifest.json")["rows"]
    c.require(summary["status"] == "pass" and len(lines) == len(entries) == len(rows) == 100, "Invalid release")
    records = {}
    for i, (line, entry, meta) in enumerate(zip(lines, entries, rows, strict=True), 1):
        case = entry["case"]
        key = f"{case['id']}@{case['version']}"
        prompt = user_message(entry)
        c.require(meta["case"] == key and meta["line"] == i and meta["split"] == "test"
                  and meta["eligible"] and meta["status"] == "qualified" and not meta["open_holds"]
                  and entry["rights"]["decision"] == "cleared" and entry["review"]["decision"] == "accepted"
                  and meta["rights_evidence_sha256"] == summary["authorization_sha256"]
                  and c.sha(line) == meta["jsonl_line_sha256"] and json.loads(line)["prompt"] == prompt,
                  "Changed eligibility, row or prompt")
        records[key] = (prompt, meta)
    c.require(len(records) == 100, "Repeated case")
    return records


def write_prompts(root, records, build):
    if build:
        keys = list(records)
        secrets.SystemRandom().shuffle(keys)
        draw = [{"id": secrets.token_hex(16), "case": k} for k in keys]
    else:
        draw = c.read_json(RUN / SEALED / "mapping.json")
    c.require(len(draw) == len({x["id"] for x in draw}) == 100
              and {x["case"] for x in draw} == set(records), "Invalid mapping")
    (root / SEALED).mkdir()
    c.write_json(root / SEALED / "mapping.json", draw)
    inputs = root / "input"
    with (inputs / "prompts.jsonl").open("xb") as out:
        for x in draw:
            out.write(c.encode({"id": x["id"], "prompt": records[x["case"]][0]}) + b"\n")
    (inputs / "SHA256SUMS").write_text(t5.inventory(inputs, t5.FILES))
    _, plan, tokens = t5.prepare(inputs)
    for x, (key, ids) in zip(draw, tokens.items(), strict=True):
        meta = records[x["case"]][1]
        c.require(key == x["id"] and plan["prompts"][key] == meta["prompt_tokens_sha256"]
                  and len(ids) == meta["tokens"]["prompt"], "T3 prompt tokens changed")
    return list(map(len, tokens.values()))


def transfer(root):
    archive = root / ARCHIVE
    members = t5.FILES | {"SHA256SUMS"}
    write_archive(archive, root / "input", members)
    names = sorted("input/" + name for name in members)
    with tarfile.open(archive) as tar:
        c.require(tar.getnames() == names, "Unexpected transfer contents")
        for item in tar:
            c.require(item.isfile() and item.mode == 0o600 and tar.extractfile(item).read() == (root / item.name).read_bytes(),
                      "Transfer mismatch")
    return names


def handoff(root, pins, records, build):
    inputs = root / "input"
    sources = {n: INPUT / n for n in t5.FROZEN} | {n: c.INPUT / n for n in t5.TOOLS}
    for model in "ABC":
        for name in c.ADAPTER_FILES:
            sources[f"{model}/{name}"] = PILOT / pins["adapters"][model]["directory"] / name
    for name, path in sources.items():
        dest = inputs / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    lengths = write_prompts(root, records, build)
    names = transfer(root)
    sealed = root / SEALED
    (sealed / "SHA256SUMS").write_text(t5.inventory(sealed, ["mapping.json"]))
    checks = dict(stage="T5 sealed preparation", date="2026-12-28", status="pass",
                  t4_inventory_sha256=T4_PIN, t4_replay=True, pins_sha256=t5.file_hash(EVAL / "pins.json"),
                  settings_sha256=t5.SETTINGS_SHA, models=t5.MODELS, runtime_lock_sha256=t5.LOCK_SHA,
                  t3_inventory_sha256=T3_PIN, sealed_replay=True, unique_opaque_ids=len(records),
                  shuffled=True, exact_qualified_user_messages=len(lengths), exact_prompt_token_hashes=len(lengths),
                  prompt_tokens=dict(min=min(lengths), max=max(lengths), total=sum(lengths)),
                  context=c.CONTEXT, max_new_tokens=c.MAX_NEW, truncation=False,
                  prompt_file_sha256=t5.file_hash(inputs / "prompts.jsonl"), archive_members=len(names),
                  archive_sha256=t5.file_hash(root / ARCHIVE), input_inventory_sha256=t5.file_hash(inputs / "SHA256SUMS"),
                  sealed_inventory_sha256=t5.file_hash(sealed / "SHA256SUMS"),
                  pending=["owner upload", "separate pod inference", "400 answers", "sealed grading"])
    (root / "checks.json").write_text(json.dumps(checks, indent=2) + "\n")
    (root / "SHA256SUMS").write_text(t5.inventory(root, [ARCHIVE, "checks.json", *names]))


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="One-time random draw. Never overwrite.")
    args = parser.parse_args()
    c.require(sys.dont_write_bytecode and __debug__, "Use python -B without optimization")
    c.require(not RUN.is_symlink() and RUN.exists() != args.build, "Use --build only for a new handoff")
    pins = gate()
    records = qualified()
    with tempfile.TemporaryDirectory(dir=PILOT) as scratch:
        temp = Path(scratch) / "handoff"
        handoff(temp, pins, records, args.build)
        hashes = private_tree(temp)
        if args.build:
            temp.rename(RUN)
        c.require(private_tree(RUN) == hashes, "Private handoff failed byte replay")
        print("PASS — 100 exact prompts. Transfer", hashes[ARCHIVE], "inventory", hashes["SHA256SUMS"])


if __name__ == "__main__":
    main()
