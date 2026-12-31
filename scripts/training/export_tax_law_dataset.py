"""Training entry point for the exporter pinned by the archived Pilot 2 verifier."""
from pathlib import Path
import sys

if not __package__:
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root), str(root / "src")]

from scripts import export_tax_law_dataset as exporter

if __name__ == "__main__":
    if sys.argv[1:2] == ["replay-20261214-t4-export-001"] and not {"-h", "--help"}.intersection(sys.argv):
        from scripts.training.replay_plan import replay_plan

        with replay_plan(1):
            exporter.main()
    else:
        exporter.main()
else:
    sys.modules[__name__] = exporter
