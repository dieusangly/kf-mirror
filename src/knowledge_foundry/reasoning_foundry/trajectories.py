"""Select exact reviewed scenario versions in the trusted generation controller."""
from .contracts import record_key, solver_input
from knowledge_foundry.shared.hashing import stable_hash


def selected_dossiers(scenarios, reviews, pins, selected):
    """Project only public inputs. The caller authenticates the review inventory."""
    selected = list(selected)
    if not selected or len(selected) != len(set(selected)):
        raise ValueError("select distinct scenario versions")
    index = {record_key(row): row for row in scenarios}
    accepted = {row["scenario"] for row in reviews if row["decision"] == "accepted"}
    result = {}
    for key in selected:
        if key not in accepted or key not in index or pins.get(key) != stable_hash(index[key]):
            raise ValueError(f"unreviewed or changed scenario: {key}")
        result[key] = solver_input(index[key])
    return result
