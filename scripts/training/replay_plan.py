"""Supply the historical plan path while an unmodified Tax Law verifier runs."""

import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]


@contextmanager
def replay_plan(pilot, *, directory=ROOT / "doc"):
    source = ROOT / f"pilots/tax-law/pilot-{pilot}/training_plan.md"
    record = source.read_bytes()
    if pilot == 3:
        # The frozen approval digest includes the original relative Markdown link.
        record = record.replace(b"../pilot-2/training_plan.md#rights-confirmation",
                                b"tax-law-pilot-2-training-plan.md#rights-confirmation")
    path = directory / f"tax-law-pilot-{pilot}-training-plan.md"
    with path.open("xb") as stream:
        try:
            stream.write(record)
            stream.flush()
            yield path
        finally:
            if path.exists() and os.path.samefile(path, stream.fileno()):
                path.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=int, choices=range(1, 5))
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.command:
        parser.error("provide the archived verification command")
    with replay_plan(args.pilot):
        raise SystemExit(subprocess.call(args.command))
