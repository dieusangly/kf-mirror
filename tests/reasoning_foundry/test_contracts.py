from copy import deepcopy
import json

from jsonschema import Draft202012Validator, ValidationError
import pytest

from knowledge_foundry.reasoning_foundry.contracts import (
    SCHEMA, duplicate_candidates, pin_records, record_key, solver_input, validate_records,
)
from knowledge_foundry.reasoning_foundry.verification import Verifier, verify


def test_portable_schema_and_record_graph(fixture):
    schema = json.loads(SCHEMA.read_bytes())
    Draft202012Validator.check_schema(schema)
    rows, base = fixture.catalog()
    reference = json.loads((fixture.FIXTURE / "reference.json").read_bytes())
    index = validate_records(reversed([*rows, base, reference]))
    assert base["records"] == pin_records(index[k] for k in base["records"])
    assert index["inspection-rule@1"]["premises"] != index["inspection-rule@1"]["conclusions"]


@pytest.mark.parametrize("kind,field,value", [
    ("vocabulary", "arguments", [{"role": "item", "type": "absent@1"}]),
    ("knowledge", "conclusions", [{"vocabulary": "inspect@1", "arguments": []}]),
    ("knowledge", "conditions", ["inspection-rule@1"]),
    ("model", "generation_scope", ["parcel-model@1"]),
    ("opportunity", "typology", ["parcel-topic@1"]),
    ("trajectory", "steps", [{"id": "a", "depends_on": ["a"], "action": "read", "output": "x", "passages": [], "facts": []}]),
    ("judgment", "outcome", "unknown_means_false"),
    ("judgment", "step_id", "missing"),
    ("source", "captured_at", "2026-02-30T25:00:00Z"),
])
def test_invalid_graph(fixture, kind, field, value):
    rows, _ = fixture.catalog()
    next(r for r in rows if r["kind"] == kind)[field] = value
    with pytest.raises((ValidationError, ValueError)):
        validate_records(rows)


def test_evolution_and_duplicate_identity(fixture):
    rows, base = fixture.catalog()
    old = next(r for r in rows if r["kind"] == "typology")
    alias = {**old, "id": "second-family"}
    assert tuple(sorted([old["id"], alias["id"]])) in duplicate_candidates([*rows, alias])
    with pytest.raises(ValueError, match="duplicate"):
        validate_records([*rows, old])
    with pytest.raises(ValueError, match="previous version"):
        validate_records([*rows, {**old, "version": 2}])
    old["definition"] = "Modified bytes at the same ID"
    with pytest.raises(ValueError, match="pin"):
        validate_records([*rows, base])


@pytest.mark.parametrize("level", ["scenario", "dossier", "fact"])
def test_reference_boundary(fixture, level):
    rows, _ = fixture.catalog()
    scenario = next(r for r in rows if r["kind"] == "scenario")
    scenario["complexity"] = "private reference canary"
    public = solver_input(scenario)
    assert "canary" not in json.dumps(public)
    public["facts"].clear()
    {"scenario": scenario, "dossier": scenario["input"], "fact": scenario["input"]["facts"][0]}[level]["answer"] = "private"
    with pytest.raises(ValidationError):
        solver_input(scenario)


def test_capability_semantics_and_unsupported(fixture):
    backend = Verifier("literal-v1", lambda inputs: (inputs["a"] == inputs["b"], "literal comparison"))
    backends = {("compare", "literal"): backend}
    assert verify("compare", "literal", {"a": 1, "b": 2}, backends)["outcome"] == "invalid"
    assert verify("compare", "legal equivalence", {}, backends)["outcome"] == "unsupported_by_verifier"
    rows, _ = fixture.catalog()
    next(r for r in rows if r["kind"] == "capability")["backend"] = "unsupported"
    with pytest.raises(ValueError, match="unsupported"):
        validate_records(rows)


def test_export_and_demonstration_review(fixture):
    rows, base = fixture.catalog()
    review = fixture.envelope("review", "sample-review", "reviewer", rows[0]["rights"],
                             target="parcel-trace@1", actor="sample expert", role="expert", timestamp=fixture.TIME,
                             mode="demonstration", decision="accepted", reason="fixture")
    with pytest.raises(ValueError, match="demonstration"):
        validate_records([*rows, review])
    review.update(mode="production", decision="pending")
    base["reviews"] = [record_key(review)]
    rights = deepcopy(rows[0]["rights"])
    export = fixture.envelope("export", "sample-export", "tester", rights, release=record_key(base),
                              target=review["target"], review=record_key(review), split_group="parcel-seal",
                              eligible_types=[], source_rights=rights, provider_rights=rights)
    validate_records([*rows, review, base, export])
    export["eligible_types"] = ["sft"]
    with pytest.raises(ValueError, match="training"):
        validate_records([*rows, review, base, export])


def test_scenario_difficulty_is_private_and_required_for_fiscal_family(fixture):
    rows, _ = fixture.catalog()
    scenario = next(r for r in rows if r["kind"] == "scenario")
    legacy = solver_input(scenario)
    scenario["typology"].append("ty-droit-fiscal@2")
    with pytest.raises(ValidationError, match="difficulty_level"):
        solver_input(scenario)
    for level in ("facile", "moyen", "difficile"):
        scenario["difficulty_level"] = level
        assert solver_input(scenario) == legacy
    scenario["difficulty_level"] = "expert"
    with pytest.raises(ValidationError):
        solver_input(scenario)
