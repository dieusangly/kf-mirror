"""Write the Foundry case catalog to stdout without opening a contributor database."""

import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))

from knowledge_foundry.applications.contributors.foundry_catalog import read_catalog, read_typology_candidates
from knowledge_foundry.applications.contributors.published_catalog import fiscal_browse_records, retained_case_catalog


if __name__ == "__main__":
    rows, base, _, _ = read_catalog(root)
    fiscal = fiscal_browse_records(root / "artifacts/reasoning-foundry", read_typology_candidates(root))
    print(json.dumps(retained_case_catalog(root, rows, base, fiscal), ensure_ascii=False, indent=2))
