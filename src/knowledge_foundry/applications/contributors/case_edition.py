"""Read the pinned T3 consultation edition without consulting historical runs."""

import json
from typing import NamedTuple

from knowledge_foundry.reasoning_foundry.contracts import check_pins, pin_records, record_key
from knowledge_foundry.reasoning_foundry.sources import resolve_passage
from knowledge_foundry.shared.hashing import file_hash, stable_hash
from knowledge_foundry.shared.paths import run_path

from .case_catalog import project_cases


class CaseEdition(NamedTuple):
    published: dict
    answers: dict
    decisions: dict
    explanations: dict
    catalog: dict


def read_case_edition(folder, manifest_sha256):
    """Verify local files and admit only complete, independently accepted case triples."""
    if file_hash(folder / "manifest.json") != manifest_sha256:
        raise ValueError("Empreinte incorrecte du manifeste des cas fiscaux.")
    manifest = json.loads((folder / "manifest.json").read_bytes())
    for name, digest in manifest["files"].items():
        path = run_path(folder, name).resolve(strict=True)
        if not path.is_relative_to(folder.resolve()) or file_hash(path) != digest:
            raise ValueError(f"Fichier de l’édition fiscale incorrect · {name}")

    def read(name):
        if name not in manifest["files"]:
            raise ValueError(f"Fichier fiscal non épinglé · {name}")
        return json.loads((folder / name).read_bytes())

    records = read("records.json")
    browse_kinds = {"scenario", "source", "passage", "typology", "vocabulary", "knowledge", "model", "opportunity"}
    if any(row["kind"] not in browse_kinds for row in records):
        raise ValueError("Version réservée dans le catalogue de consultation.")
    published = {record_key(row): row for row in records}
    answers = {record_key(row): row for row in read("answers.json")}
    explanations = {record_key(row): row for row in read("explanations.json")}
    decisions = {row["target"]: row for row in read("review/decisions.json")}
    lineage = read("lineage.json")
    catalog = read("case-catalog.json")
    if catalog != project_cases(records, lineage, folder.name, prefix="fiscal/"):
        raise ValueError("Catalogue des cas incompatible avec la lignée fiscale.")
    scenarios = {key for key, row in published.items() if row["kind"] == "scenario"}
    if (len(lineage) != len(scenarios) or {row["scenario"] for row in lineage} != scenarios
            or {row["reference"] for row in lineage} != answers.keys() or answers.keys() != decisions.keys()
            or {row["explanation"] for row in lineage} != explanations.keys()
            or any(row["split"] not in {"train", "dev"} for row in lineage)):
        raise ValueError("Couverture fiscale incohérente.")
    for row in lineage:
        case, answer, explanation = published[row["scenario"]], answers[row["reference"]], explanations[row["explanation"]]
        decision = decisions[row["reference"]]
        targets = {row["scenario"]: row["sha256"], row["reference"]: row["reference_sha256"],
                   row["explanation"]: row["explanation_sha256"]}
        if (row["group"] != case["group"] or answer["scenario"] != row["scenario"]
                or explanation["scenario"] != row["scenario"] or explanation["reference"] != row["reference"]
                or decision["decision"] != "accepted" or decision["role"] != "independent_reviewer"
                or row["decision_sha256"] != stable_hash(decision) or row["decision"] != record_key(decision)
                or decision["targets"] != targets or pin_records([case, answer, explanation]) != targets):
            raise ValueError(f"Relecture fiscale incomplète · {row['scenario']}")
        facts = {fact["id"] for fact in case["input"]["facts"]}
        seen = set()
        for step in explanation["steps"]:
            if (not set(step["facts"]) <= facts or not set(step["depends_on"]) <= seen or step["id"] in seen
                    or any(published[p]["source"] not in case["input"]["sources"] for p in step["passages"])):
                raise ValueError(f"Étape fiscale incohérente · {row['explanation']}/{step['id']}")
            seen.add(step["id"])
        if not seen:
            raise ValueError(f"Explication fiscale vide · {row['explanation']}")
    source_pins = read("source-pins.json")
    for pin, source in published.items():
        if source["kind"] == "source":
            check_pins({pin: source_pins[pin]["record_sha256"]}, published)
            if (source_pins[pin]["path"] != source["path"] or source_pins[pin]["original_sha256"] != source["sha256"]
                    or manifest["files"].get("sources/" + source["path"]) != source["sha256"]):
                raise ValueError(f"Édition fiscale non épinglée · {pin}")
        elif source["kind"] == "passage":
            resolve_passage(folder / "sources", published[source["source"]], source)
    return CaseEdition(published, answers, decisions, {row["scenario"]: row for row in explanations.values()}, catalog)
