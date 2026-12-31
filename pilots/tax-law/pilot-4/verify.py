"""Audit the pod result tree or extract a verified download into a fresh private directory."""

import argparse
import hashlib
import os
import shutil
import tarfile
import tempfile
from pathlib import Path

from common import (
    ADAPTER_FILES, EPOCHS, INPUT, RESULTS, TRIALS, Chat, load_splits, read_json, require,
)
from generate import audit, prepare

ARCHIVE = "pilot4-validation.tar.gz"
REQUIRED = {"input.sha256", "runtime.txt", "smoke.json", "training.json",
            "generation.json", "answers.jsonl"}
OPTIONAL = set()
for stage in ("train", "validation"):
    REQUIRED.update([f"gpu-{stage}.txt", f"runtime-{stage}.log", f"{stage}.log"])
for trial in TRIALS:
    folder = f"checkpoints/{trial}"
    REQUIRED.update([f"{folder}/steps.jsonl", f"{folder}/metrics.json"])
    for epoch in EPOCHS:
        REQUIRED.update(f"{folder}/epoch-{epoch}/{name}" for name in ADAPTER_FILES)
        OPTIONAL.add(f"{folder}/epoch-{epoch}/README.md")


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(root, files):
    return "".join(f"{file_hash(root / name)}  {name}\n" for name in sorted(files))


def inspect_results(root, inputs):
    files = set()
    for path in root.rglob("*"):
        require(not path.is_symlink(), "Unexpected link")
        if not path.is_dir():
            require(path.is_file() and path.stat().st_size > 0, "Empty or invalid result")
            files.add(str(path.relative_to(root)))
    files.remove("SHA256SUMS")
    require(REQUIRED <= files <= REQUIRED | OPTIONAL, "Missing or unexpected output")
    require((root / "SHA256SUMS").read_text() == inventory(root, files), "Result inventory mismatch")
    require((root / "input.sha256").read_bytes() == (inputs / "SHA256SUMS").read_bytes(), "Wrong package")
    require((root / "runtime.txt").read_bytes() == (inputs / "runtime.lock").read_bytes(), "Wrong dependencies")
    for stage in ("train", "validation"):
        require("A40" in (root / f"gpu-{stage}.txt").read_text()
                and "13.0" in (root / f"runtime-{stage}.log").read_text(), "Unexpected GPU runtime")
    chat = Chat(inputs / "pins")
    plan, _ = prepare(root, inputs, chat, load_splits(inputs, chat))
    require(read_json(root / "generation.json") == plan, "Generation manifest mismatch")
    audit(root / "answers.jsonl", plan, chat)
    print("PASS: verified inputs, logs, metrics, both D checkpoints and 75 validation answers.")


def unpack(archive, expected):
    require(archive.name == ARCHIVE and file_hash(archive) == expected
            and archive.with_name(ARCHIVE + ".sha256").read_text() == f"{expected}  {ARCHIVE}\n",
            "Archive or terminal checksum mismatch")
    dest = archive.parent / RESULTS
    require(not dest.exists() and not dest.is_symlink(), "Existing results")
    allowed = {"results/" + name for name in REQUIRED | OPTIONAL | {"SHA256SUMS"}}
    directories = {str(p) for name in allowed for p in Path(name).parents if str(p) != "."}
    with tempfile.TemporaryDirectory(dir=archive.parent) as tmp, tarfile.open(archive, "r:gz") as source:
        root = Path(tmp) / RESULTS
        for member in source:
            if member.isdir():
                require(member.name in directories, "Unexpected return directory")
                directories.remove(member.name)
                continue
            require(member.isfile() and member.name in allowed, "Unexpected archive member")
            allowed.remove(member.name)
            path = Path(tmp) / member.name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                shutil.copyfileobj(source.extractfile(member), out)
        inspect_results(root, INPUT)
        root.rename(dest)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", type=Path)
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if args.download:
        unpack(args.download, args.sha256)
    else:
        inspect_results(RESULTS, INPUT)
