"""Read the registry of proposed Foundry typologies."""

import json

from knowledge_foundry.reasoning_foundry.contracts import validate_records
from knowledge_foundry.shared.paths import REPOSITORY_ROOT


def read_typology_candidates(root=REPOSITORY_ROOT):
    rows = json.loads((root / "config/reasoning-foundry-typology-candidates.json").read_bytes())
    validate_records(rows)
    if any(row["kind"] != "typology" or row["review_state"] != "candidate" for row in rows):
        raise ValueError("Le registre de propositions requiert des typologies candidates.")
    return rows
