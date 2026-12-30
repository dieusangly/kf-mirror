"""Trial D sealed inference and offline return checks. Only 'run' loads weights."""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import tarfile
import tempfile
import time
from pathlib import Path

import common as c
import generate as g

ADAPTER = "7d7f12cd70644f28be846d4ee7e8366d5c0073c163f765a50290b810d5ed8323"
SETTINGS = "77d17d9a8c8660eca0962031bea4ec8636df4c44535d788711e2f2d0c5fff376"
LOCK = "f9e847372e9c27eccdc482b93778d3fbf242ddafb9a6d61affa1496cd8588a27"
INPUTS = {"common.py", "generate.py", "audit.py", "requirements.txt", "runtime.lock",
          "inference.py", "inference.sh", "prompts.jsonl", *("pins/" + n for n in c.FILES),
          *("D/" + n for n in c.ADAPTER_FILES)}
OUTPUTS = {"input.sha256", "runtime.txt", "gpu.txt", "runtime.log", "inference.log",
           "generation.json", "answers.jsonl"}
ARCHIVE = "pilot4-answers.tar.gz"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(root, files):
    return "".join(f"{sha(root / n)}  {n}\n" for n in sorted(files)).encode()


def inspect_tree(root, files):
    expected = files | {"SHA256SUMS"}
    folders = {str(Path(n).parent) for n in files} - {"."}
    c.require(root.is_dir() and not root.is_symlink(), "Invalid root")
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        c.require(not path.is_symlink(), "Unexpected link")
        if path.is_dir():
            c.require(name in folders, "Unexpected directory")
        else:
            c.require(name in expected and path.is_file() and path.stat().st_nlink == 1
                      and path.stat().st_size, "Unexpected, linked or empty file")
            expected.remove(name)
    c.require(not expected and (root / "SHA256SUMS").read_bytes() == inventory(root, files),
              "Incomplete or changed inventory")


def read_prompts(raw, chat):
    tokens = {}
    for line in raw.splitlines(keepends=True):
        row = json.loads(line)
        c.require(set(row) == {"id", "prompt"} and c.encode(row) + b"\n" == line
                  and isinstance(row["id"], str) and re.fullmatch("[0-9a-f]{32}", row["id"])
                  and row["id"] not in tokens, "Invalid prompt record")
        tokens[row["id"]] = chat.prompt(row["prompt"])
    c.require(len(tokens) == len({c.digest(ids) for ids in tokens.values()}) == 100,
              "Expected 100 distinct prompts")
    return tokens


def prepare():
    inspect_tree(c.INPUT, INPUTS)
    c.require(c.digest(g.SETTINGS) == SETTINGS and sha(c.INPUT / "runtime.lock") == LOCK
              and c.adapter_hash(c.INPUT / "D") == ADAPTER, "T4 freeze mismatch")
    chat = c.Chat(c.INPUT / "pins")
    tokens = read_prompts((c.INPUT / "prompts.jsonl").read_bytes(), chat)
    plan = dict(split="test", models={"D": ADAPTER}, settings=g.SETTINGS, settings_sha256=SETTINGS,
                prompts={k: c.digest(v) for k, v in tokens.items()})
    return chat, plan, tokens


def audit(path, plan, chat, resume=False):
    # Always derive order from the verified JSONL. The saved JSON manifest sorts keys.
    keys = list(plan["prompts"])
    c.require(len(keys) == 100 and plan["models"] == {"D": ADAPTER}, "Wrong test plan")
    if resume and not path.exists():
        return 0
    count = 0
    with path.open("rb+" if resume else "rb") as stream:
        while line := stream.readline():
            if resume and not line.endswith(b"\n"):
                stream.truncate(stream.tell() - len(line))
                break
            row = json.loads(line)
            c.require(count < 100 and c.encode(row) + b"\n" == line
                      and row.pop("sha256") == c.digest(row), "Invalid answer record")
            ids = row["token_ids"]
            seconds = row["batch_seconds"]
            c.require(isinstance(ids, list) and 0 < len(ids) <= c.MAX_NEW
                      and all(type(i) is int and i >= 0 for i in ids)
                      and type(row["new_tokens"]) is int and type(seconds) in (float, int)
                      and math.isfinite(seconds) and seconds > 0, "Invalid tokens or timing")
            expected = {**g.identity(plan, "D", keys[count]), **g.answer(chat, ids), "batch_seconds": seconds}
            c.require(row == expected and row["answer"].strip(), "Wrong answer, order, stop or pins")
            count += 1
    c.require(resume or count == 100, "Incomplete return")
    return count


def run(chat, plan, tokens):
    path = c.RESULTS / "answers.jsonl"
    manifest = c.RESULTS / "generation.json"
    if manifest.exists():
        c.require(c.read_json(manifest) == plan, "Cannot resume with changed inputs")
    else:
        c.require(not path.exists(), "Missing manifest")
        c.write_json(manifest, plan)
    done = audit(path, plan, chat, resume=True)
    if done == len(tokens):
        return
    from peft import PeftModel

    # Same loader options as T4, with the frozen adapter supplied as an input.
    model = PeftModel.from_pretrained(c.load_base(), str(c.INPUT / "D"), is_trainable=False,
                                      autocast_adapter_dtype=False).eval()
    keys = list(tokens)
    with path.open("ab") as stream:
        for i in range(done - done % g.BATCH, len(keys), g.BATCH):
            batch = keys[i:i + g.BATCH]
            started = time.monotonic()
            replies = g.generate_batch(model, chat, [tokens[k] for k in batch])
            seconds = time.monotonic() - started
            for j, (key, reply) in enumerate(zip(batch, replies, strict=True), i):
                if j < done:  # Keep original padding on a mid-batch restart.
                    continue
                row = {**g.identity(plan, "D", key), **reply, "batch_seconds": seconds}
                stream.write(c.encode({**row, "sha256": c.digest(row)}) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
            print("D", i + len(batch), "of 100 committed,", round(seconds, 3), "s/batch")
    audit(path, plan, chat)


def verify(root, chat, plan):
    inspect_tree(root, OUTPUTS)
    c.require((root / "input.sha256").read_bytes() == (c.INPUT / "SHA256SUMS").read_bytes()
              and sha(root / "runtime.txt") == LOCK
              and "A40" in (root / "gpu.txt").read_text()
              and (root / "runtime.log").read_text().split() == ["3.12", "2.14.1+cu130", "13.0"],
              "Package or runtime mismatch")
    c.require(c.read_json(root / "generation.json") == plan, "Wrong generation manifest")
    audit(root / "answers.jsonl", plan, chat)
    print("PASS — verified return inventory, runtime and 100 ordered D answers.")


def download(archive, pin, chat, plan):
    c.require(archive.name == ARCHIVE and sha(archive) == pin
              and archive.with_name(ARCHIVE + ".sha256").read_bytes() == f"{pin}  {ARCHIVE}\n".encode(),
              "Archive does not match terminal and sidecar")
    dest = archive.parent / "results"
    c.require(not dest.exists() and not dest.is_symlink(), "Existing results")
    allowed = {"results/" + name for name in OUTPUTS | {"SHA256SUMS"}}
    with tempfile.TemporaryDirectory(dir=archive.parent) as tmp, tarfile.open(archive, "r:gz") as source:
        root = Path(tmp) / "results"
        root.mkdir()
        for member in source:
            c.require(member.isfile() and member.name in allowed and 0 < member.size <= 64 * 2**20,
                      "Unexpected return member")
            allowed.remove(member.name)
            with (Path(tmp) / member.name).open("xb") as out:
                shutil.copyfileobj(source.extractfile(member), out)
        c.require(not allowed, "Incomplete archive")
        verify(root, chat, plan)
        root.rename(dest)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "run", "verify", "download"])
    parser.add_argument("--sha256")
    args = parser.parse_args()
    try:
        chat, plan, tokens = prepare()
        print("PASS — T4 settings, D epoch 2 and 100 distinct prompts.")
        if args.action == "run":
            run(chat, plan, tokens)
        elif args.action == "verify":
            verify(c.RESULTS, chat, plan)
        elif args.action == "download":
            download(Path(ARCHIVE), args.sha256, chat, plan)
    except Exception as exc:
        raise SystemExit(f"T5 {args.action} failed ({type(exc).__name__}). Stop for sealed review.") from None
