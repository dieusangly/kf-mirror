"""Write the Foundry case catalog to stdout without opening a contributor database."""

import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))

from knowledge_foundry.applications.contributors.published_catalog import CASE_EDITION, installed_case_edition


if __name__ == "__main__":
    edition = installed_case_edition(root / "artifacts/reasoning-foundry")
    if edition is None:
        sys.exit(f"Édition de consultation indisponible · {CASE_EDITION}")
    print(json.dumps(edition.catalog, ensure_ascii=False, indent=2))
