"""Launch the standalone Reasoning Foundry workspace from the checkout."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from knowledge_foundry.applications.contributors.http import main


if __name__ == "__main__":
    main("foundry")
