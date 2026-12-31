"""Keep the original validator import available to the frozen parsing audit."""
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evaluation import validate_artifact_examples as validator

if __name__ == "__main__":
    raise SystemExit(validator.main())
else:
    sys.modules[__name__] = validator
