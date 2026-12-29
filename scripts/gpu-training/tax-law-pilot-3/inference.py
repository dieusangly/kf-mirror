"""T5 owner entry point and offline verifier. Only 'run' loads models."""

import argparse
import hashlib
import json
import os
import re
import shutil
import tarfile
import tempfile
from pathlib import Path

import common as c
import generate as g

MODELS = {
    "base": "2c19e3a28da3643ba6d915fd4aa060669e9b471bf71205b60a17519ada6be3bb",
    "A": c.A_HASH,
    "B": "b9aff60ee5b5b5a463a7154c998379c1061f93dbcfd4546facdf28cc110704bd",
    "C": "7da1b103b05ee491909872f2c0abbcec9945b62856a44ea8e1c5b5350c2ca0c2",
}
SETTINGS_SHA = "13867186483b6f4d4db766420d8a4381592f938b42f337dbbcf5ac2eec712e53"
LOCK_SHA = "f9e847372e9c27eccdc482b93778d3fbf242ddafb9a6d61affa1496cd8588a27"
FROZEN = {"common.py", "generate.py", "audit.py", "requirements.txt", "runtime.lock",
          *("pins/" + name for name in c.FILES)}
TOOLS = {"inference.py", "inference.sh"}
FILES = FROZEN | TOOLS | {"prompts.jsonl"} | {
    f"{model}/{name}" for model in "ABC" for name in c.ADAPTER_FILES
}
OUTPUTS = {"input.sha256", "runtime.txt", "gpu.txt", "runtime.log", "inference.log",
           "generation.json", "answers.jsonl"}
ARCHIVE = "pilot3-answers.tar.gz"


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(root, files):
    return "".join(f"{file_hash(root / name)}  {name}\n" for name in sorted(files))


def inspect_tree(root, files):
    expected = files | {"SHA256SUMS"}
    folders = {str(Path(name).parent) for name in files} - {"."}
    for path in root.rglob("*"):
        name = str(path.relative_to(root))
        c.require(not path.is_symlink(), "Unexpected link")
        if path.is_dir():
            c.require(name in folders, "Unexpected directory")
        else:
            c.require(name in expected and path.is_file() and path.stat().st_size, "Unexpected or empty file")
            expected.remove(name)
    c.require(not expected and (root / "SHA256SUMS").read_bytes() == inventory(root, files).encode(),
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


def prepare(inputs):
    inspect_tree(inputs, FILES)
    c.require(c.digest([c.MODEL, c.REVISION]) == MODELS["base"]
              and c.digest(g.SETTINGS) == SETTINGS_SHA and file_hash(inputs / "runtime.lock") == LOCK_SHA,
              "Wrong base, generation settings or runtime")
    for model in "ABC":
        c.require(c.adapter_hash(inputs / model) == MODELS[model], "Wrong adapter")
    chat = c.Chat(inputs / "pins")
    tokens = read_prompts((inputs / "prompts.jsonl").read_bytes(), chat)
    plan = dict(split="test", models=MODELS, settings=g.SETTINGS, settings_sha256=SETTINGS_SHA,
                prompts={k: c.digest(v) for k, v in tokens.items()})
    return chat, plan, tokens


def verify(root, inputs, chat, plan):
    inspect_tree(root, OUTPUTS)
    c.require((root / "input.sha256").read_bytes() == (inputs / "SHA256SUMS").read_bytes()
              and file_hash(root / "runtime.txt") == LOCK_SHA
              and "A40" in (root / "gpu.txt").read_text()
              and "13.0" in (root / "runtime.log").read_text(), "Package or runtime mismatch")
    c.require(c.read_json(root / "generation.json") == plan, "Unexpected generation manifest")
    g.audit(root / "answers.jsonl", plan, chat)
    print("PASS — verified return inventory, runtime and 4 × 100 unique answers.")


def download(archive, pin, inputs, chat, plan):
    c.require(archive.name == ARCHIVE and file_hash(archive) == pin
              and archive.with_name(ARCHIVE + ".sha256").read_bytes() == f"{pin}  {ARCHIVE}\n".encode(),
              "Archive does not match terminal and sidecar")
    dest = archive.parent / "results"
    c.require(not dest.exists() and not dest.is_symlink(), "Existing results")
    allowed = {"results/" + name for name in OUTPUTS | {"SHA256SUMS"}}
    with tempfile.TemporaryDirectory(dir=archive.parent) as tmp, tarfile.open(archive, "r:gz") as source:
        root = Path(tmp) / "results"
        root.mkdir()
        for member in source:
            if member.isdir() and member.name == "results":
                continue
            c.require(member.isfile() and member.name in allowed, "Unexpected return member")
            allowed.remove(member.name)
            with (Path(tmp) / member.name).open("xb") as out:
                shutil.copyfileobj(source.extractfile(member), out)
        verify(root, inputs, chat, plan)
        root.rename(dest)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "run", "verify", "download"])
    parser.add_argument("--sha256")
    args = parser.parse_args()
    chat, plan, tokens = prepare(c.INPUT)
    print("PASS — T4 settings, four model identities and 100 prompts. Longest prompt:", max(map(len, tokens.values())))
    if args.action == "run":
        def load(name):
            return g.inference_model(None if name == "base" else c.INPUT / name)

        g.run(c.RESULTS, plan, tokens, chat, load,
              lambda model, batch: g.generate_batch(model, chat, batch), g.budget_check)
    elif args.action == "verify":
        verify(c.RESULTS, c.INPUT, chat, plan)
    elif args.action == "download":
        download(Path(ARCHIVE), args.sha256, c.INPUT, chat, plan)


if __name__ == "__main__":
    main()
