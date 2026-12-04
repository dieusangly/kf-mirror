"""Structural and cross-record validation for versioned Reasoning Foundry records."""
from copy import deepcopy
from collections import defaultdict
from datetime import datetime
from functools import lru_cache
from graphlib import TopologicalSorter
import json

from jsonschema import Draft202012Validator, FormatChecker

from knowledge_foundry.shared.hashing import stable_hash
from knowledge_foundry.shared.paths import REPOSITORY_ROOT, run_path


SCHEMA = REPOSITORY_ROOT / "schemas/reasoning-foundry-v2.json"


@lru_cache(maxsize=1)
def _validators():
    schema = json.loads(SCHEMA.read_bytes())
    branches = schema.pop("oneOf")
    # Use the same closed schema for every entry point, with specific field errors.
    return {
        branch["$ref"].rsplit("/", 1)[-1]: Draft202012Validator(
            {**schema, "allOf": [branch]}, format_checker=FormatChecker()
        )
        for branch in branches
    }


def record_key(record):
    return f"{record['id']}@{int(record['version'])}"


def validate_record(record, kind=None):
    """Check one record without consulting earlier runs or a database."""
    actual = record.get("kind") if isinstance(record, dict) else None
    if not isinstance(actual, str) or actual not in _validators() or (kind and kind != actual):
        raise ValueError(f"expected {kind or 'known record kind'}, got {actual!r}")
    json.dumps(record, allow_nan=False)
    _validators()[actual].validate(record)
    for field in ("captured_at", "timestamp", "submitted_at"):
        if field in record and datetime.fromisoformat(record[field]).tzinfo is None:
            raise ValueError("timestamp must include timezone")
    for scope in (record.get("scope"), record.get("impact_scope")):
        if isinstance(scope, dict) and scope.get("effective_from", "") > scope.get("effective_until", "9999-12-31"):
            raise ValueError("inverted scope interval")
    if record["version"] > 1:
        if record.get("supersedes") != f"{record['id']}@{record['version'] - 1}":
            raise ValueError("revision must bind its previous version")
    elif "supersedes" in record:
        raise ValueError("first version cannot supersede another record")
    if actual == "source":
        run_path(REPOSITORY_ROOT, record["path"])
        if record.get("effective_from", "") > record.get("effective_until", "9999-12-31"):
            raise ValueError("inverted effective interval")
    elif actual == "passage":
        locator = record["locator"]
        if locator["end"] - locator["start"] != len(record["excerpt"]):
            raise ValueError("locator span differs from excerpt length")
    elif actual == "scenario":
        facts = record["input"]["facts"]
        if len({fact["id"] for fact in facts}) != len(facts):
            raise ValueError("duplicate fact ID")
    elif actual == "trajectory":
        previous = set()
        for step in record["steps"]:
            if step["id"] in previous or not previous.issuperset(step["depends_on"]):
                raise ValueError("duplicate step or dependency outside preceding steps")
            previous.add(step["id"])



def solver_input(scenario):
    """Return only the validated public dossier, independent of author metadata."""
    validate_record(scenario, "scenario")
    return deepcopy(scenario["input"])


# Typed edges are version pins. Documentary cross-references can be reciprocal.
_LINKS = {
    "passage": {"source": "source"},
    "typology": {"parents": "typology", "related": "typology"},
    "vocabulary": {"passages": "passage"},
    "knowledge": {"vocabulary": "vocabulary", "passages": "passage", "conditions": "knowledge",
                  "exceptions": "knowledge", "dependencies": "knowledge"},
    "model": {"vocabulary": "vocabulary", "knowledge": "knowledge", "sources": "source",
              "typology": "typology", "reviews": "review", "generation_scope": "knowledge"},
    "opportunity": {"knowledge": "knowledge", "typology": "typology", "model": "model", "sources": "source"},
    "scenario": {"opportunities": "opportunity", "typology": "typology", "model": "model"},
    "reference": {"scenario": "scenario", "passages": "passage"},
    "trajectory": {"scenario": "scenario"},
    "judgment": {"trajectory": "trajectory", "capability": "capability", "reference": "reference", "passages": "passage"},
    "review": {"target": None},
    "contribution": {"inputs": None, "targets": None, "typology": "typology", "promotion_of": "contribution"},
    "event": {"subject": None, "linked": None},
    "request": {"base": "release", "contributions": "contribution", "inputs": None},
    "result": {"base": "release", "request": "request", "changes": None},
    "release": {"base": "release", "records": None, "inputs": None, "reviews": "review",
                "judgments": "judgment", "supersessions": None},
    "export": {"release": "release", "target": None, "review": "review"},
}


def dependencies(record):
    kind = record["kind"]
    if "supersedes" in record:
        yield record["supersedes"], kind
    for field, expected in _LINKS.get(kind, {}).items():
        value = record.get(field)
        if value is not None:
            for key in ([value] if isinstance(value, str) else value):
                yield key, expected
    if kind == "scenario":
        for key in record["input"]["sources"]:
            yield key, "source"
    if kind == "trajectory":
        for step in record["steps"]:
            for key in step["passages"]:
                yield key, "passage"
    if kind == "vocabulary":
        for arg in record["arguments"]:
            yield arg["type"], "vocabulary"
    if kind == "result":
        for keys in record["impact"].values():
            for key in keys:
                yield key, None


def closure(seeds, edges):
    seen = set()
    pending = list(seeds)
    while pending:
        key = pending.pop()
        if key not in seen:
            seen.add(key)
            pending.extend(edges.get(key, ()))
    return seen


def pin_records(records):
    return {record_key(row): stable_hash(row) for row in records}


def check_pins(pins, index):
    for key, digest in pins.items():
        if key not in index or stable_hash(index[key]) != digest:
            raise ValueError(f"unresolved or changed content pin: {key}")


def _check_judgment(judgment, steps):
    root = judgment["step_id"]
    if not any(step["id"] == root for step in steps):
        raise ValueError("judgment refers to an unknown step")
    reachable = {root}
    for step in steps:
        if reachable.intersection(step["depends_on"]):
            reachable.add(step["id"])
    if not set(judgment["affected_descendants"]) <= reachable - {root}:
        raise ValueError("affected step is not a descendant")


def _check_export(record, index, allowed_uses):
    target = index[record["target"]]
    review = index[record["review"]]
    if review["target"] != record["target"]:
        raise ValueError("export review covers a different record version")
    if target["kind"] == "judgment":
        target = index[target["trajectory"]]
    if target["kind"] in ("reference", "trajectory"):
        target = index[target["scenario"]]
    if target["kind"] != "scenario" or record["split_group"] != target["group"]:
        raise ValueError("export split group must match the subject scenario")
    uses = allowed_uses.intersection(record["source_rights"]["allowed_uses"], record["provider_rights"]["allowed_uses"])
    if "demo" in record["eligible_types"] and "demo" not in uses:
        raise ValueError("demo declaration requires permitted demo use")
    if set(record["eligible_types"]) - {"demo"}:
        if "training" not in uses:
            raise ValueError("training declaration requires confirmed training use throughout its dependencies")
        if review["decision"] != "accepted" or review["role"] not in {"expert", "independent_reviewer"} or review["mode"] != "production":
            raise ValueError("training declaration requires an authorized acceptance decision")




def _check_model_member(record, index):
    model = index[record["model"]]
    if not set(record["typology"]) <= set(model["typology"]):
        raise ValueError("typology outside pinned model")
    if record["kind"] == "scenario":
        if any(index[key]["model"] != record["model"] for key in record["opportunities"]):
            raise ValueError("scenario and opportunity models differ")
        sources = record["input"]["sources"]
    else:
        sources = record["sources"]
        if not set(record["knowledge"]) <= set(model["generation_scope"]):
            raise ValueError("opportunity outside generation scope")
    if not set(sources) <= set(model["sources"]):
        raise ValueError("source outside model")
    dimensions = {index[key]["dimension"] for key in record["typology"]}
    if dimensions != {"family", "topic", "category", "problem"}:
        raise ValueError("missing typology dimension")


def _check_semantics(record, index, edges):
    kind = record["kind"]
    if kind == "typology":
        if any(index[k]["dimension"] != record["dimension"] for k in record["parents"]):
            raise ValueError("parent has different typology dimension")
    elif kind == "vocabulary":
        roles = [a["role"] for a in record["arguments"]]
        if len(roles) != len(set(roles)) or any(
            index[a["type"]]["declaration"] not in {"entity_type", "concept"} for a in record["arguments"]
        ):
            raise ValueError("invalid role or argument type")
    elif kind == "knowledge":
        for expr in record["premises"] + record["conclusions"]:
            if expr["vocabulary"] not in record["vocabulary"]:
                raise ValueError("expression uses undeclared vocabulary")
            if len(expr["arguments"]) != len(index[expr["vocabulary"]]["arguments"]):
                raise ValueError("expression arity differs from declaration")
    elif kind == "model":
        if "rf-2" not in record["schema_versions"] or not set(record["generation_scope"]) <= set(record["knowledge"]):
            raise ValueError("invalid schema or generation scope")
        if any(index[k]["admission"] != "admitted" for k in record["sources"]):
            raise ValueError("model requires admitted sources")
        for key in record["generation_scope"]:
            if index[key]["review_state"] in {"rejected", "withdrawn", "disputed", "requires_revision"}:
                raise ValueError("unresolved knowledge in generation scope")
            if record["review_state"] == "accepted" and index[key]["review_state"] != "accepted":
                raise ValueError("accepted model requires reviewed generation scope")
        for key in record["knowledge"]:
            item = index[key]
            if not set(item["vocabulary"]) <= set(record["vocabulary"]) or any(
                index[p]["source"] not in record["sources"] for p in item["passages"]
            ):
                raise ValueError("knowledge outside pinned model")
    elif kind in {"scenario", "opportunity"}:
        _check_model_member(record, index)
    elif kind in {"reference", "trajectory"}:
        dossier = index[record["scenario"]]["input"]
        if any(index[k]["source"] not in dossier["sources"] for k, target in dependencies(record) if target == "passage"):
            raise ValueError("passage outside scenario source scope")
        if kind == "trajectory":
            facts = {f["id"] for f in dossier["facts"]}
            if any(not set(step["facts"]) <= facts for step in record["steps"]):
                raise ValueError("step cites unknown fact")
    elif kind == "judgment":
        trajectory = index[record["trajectory"]]
        _check_judgment(record, trajectory["steps"])
        if any(index[k]["scenario"] != trajectory["scenario"] for k in record["reference"]):
            raise ValueError("judgment reference covers different scenario")
        if index[record["capability"]]["backend"] == "unsupported" and record["outcome"] in {"valid", "invalid"}:
            raise ValueError("unsupported capability cannot decide validity")
    elif kind == "event":
        subject = index[record["subject"]]
        events = {"mode": {"configure"}, "contribution": {"submit", "promote", "qualify"},
                  "request": {"authorize", "execution", "recheck"}, "result": {"receive"}, "review": {"review"}}
        if record["transition"] not in events.get(subject["kind"], set()):
            raise ValueError("event transition differs from subject")
        if subject["kind"] == "contribution" and (subject["admission"] != record["status"]
                or subject["original_mode"] != record["original_mode"]):
            raise ValueError("event differs from immutable contribution version")
    elif kind == "contribution":
        category = record["category"]
        expected_targets = {"revised_source": {"source"}, "knowledge_correction": {"knowledge", "model", "vocabulary"},
                            "scenario_correction": {"scenario", "reference"}, "trajectory_correction": {"trajectory"}}
        if category in expected_targets and (not record["targets"] or any(
                index[k]["kind"] not in expected_targets[category] for k in record["targets"])):
            raise ValueError("contribution requires an exact matching target")
        if category in {"positive_review", "negative_review"} and not record["targets"]:
            raise ValueError("review requires an exact target")
        if category in {"new_source", "revised_source"} and not any(index[k]["kind"] == "source" for k in record["inputs"]):
            raise ValueError("source contribution requires an exact edition")
        if record["original_mode"] == "demonstration":
            if record["eligible"] or record["admission"] not in {"recorded", "withdrawn"} or record["promotion_of"]:
                raise ValueError("demonstration contribution is history only")
        elif record["eligible"] != (record["admission"] == "admitted"):
            raise ValueError("processing eligibility requires admission")
        for key in record["promotion_of"]:
            if index[key]["original_mode"] != "demonstration" or index[key]["admission"] != "recorded":
                raise ValueError("invalid promotion origin")
    elif kind == "request":
        check_pins(record["inputs"], index)
        if stable_hash(index[record["base"]]) != record["base_sha256"]:
            raise ValueError("request base digest mismatch")
        if record["path"] == "incremental" and not record["contributions"]:
            raise ValueError("incremental request needs admitted inputs")
        if any(not index[k]["eligible"] for k in record["contributions"]):
            raise ValueError("ineligible request contribution")
        if set(record["outputs"]) != set(record["output_kinds"]):
            raise ValueError("request output identities differ")
        base_versions = {index[k]["id"]: index[k]["version"] for k in index[record["base"]]["records"]}
        review_targets = set(record["inputs"]) | {
            f"{identity}@{base_versions.get(identity, 0) + 1}" for identity in record["outputs"]
        }
        if any(isinstance(req, dict) and req["target"] not in review_targets for req in record["required_review"]):
            raise ValueError("required review target outside authorized versions")
        if record["no_generation"] != (not set(record["operations"]) - {"review_release_export"}):
            raise ValueError("inconsistent no-generation disposition")
    elif kind == "result":
        request = index[record["request"]]
        if (stable_hash(request) != record["request_sha256"] or record["base"] != request["base"]
                or record["base_sha256"] != request["base_sha256"] or record["run"]["inputs"] != request["inputs"]
                or record["run"]["outputs"] != record["changes"]):
            raise ValueError("result bindings differ from request or run")
        check_pins(record["changes"], index)
        if any(isinstance(req, dict) for req in request["required_review"]):
            if request["required_review"] != record["required_review"]:
                raise ValueError("result differs from authorized review requirements")
    elif kind == "review":
        if record["decision"] == "accepted" and record["mode"] != "production":
            raise ValueError("demonstration review cannot authorize acceptance")
        if record["role"] == "independent_reviewer" and record["actor"] == index[record["target"]]["origin"]["actor"]:
            raise ValueError("self-review cannot be independent")
    elif kind == "release":
        check_pins(record["inputs"], index)
        check_pins(record["records"], index)
        if len({index[k]["id"] for k in record["records"]}) != len(record["records"]):
            raise ValueError("release contains conflicting active versions")
        selected = [index[k] for k in record["records"]]
        groups = {row["group"] for row in selected if row["kind"] == "scenario"}
        if set(record["split_groups"]) != groups:
            raise ValueError("release split groups differ from selected scenarios")
        for row in [record, *selected]:
            rights = row["rights"]
            if rights["status"] == "unresolved" or record["use"] not in rights["allowed_uses"]:
                raise ValueError("rights outside release use")
    elif kind == "export":
        release = index[record["release"]]
        if record["target"] not in release["records"] or record["review"] not in release["reviews"]:
            raise ValueError("declaration outside reviewed release")
        upstream = closure([record["target"], record["review"]], edges)
        uses = set(record["rights"]["allowed_uses"])
        for key in upstream:
            uses.intersection_update(index[key]["rights"]["allowed_uses"])
        _check_export(record, index, uses)
        if "demo" in record["eligible_types"] and release["use"] != "demo":
            raise ValueError("demo export requires a permitted demo release")
        if set(record["eligible_types"]) - {"demo"}:
            raise ValueError("training requires externally qualified verifier, rights and release decisions")


def validate_records(records):
    """Validate a closed historical collection; return its version-keyed index."""
    index = {}
    kinds = {}
    for record in records:
        validate_record(record)
        key = record_key(record)
        if key in index or kinds.setdefault(record["id"], record["kind"]) != record["kind"]:
            raise ValueError(f"duplicate or inconsistent record identity: {key}")
        index[key] = record

    edges = defaultdict(set)
    ordering = TopologicalSorter()
    for key, row in index.items():
        for target, expected in dependencies(row):
            if target not in index or (expected and index[target]["kind"] != expected):
                raise ValueError(f"{key} requires {expected or 'record'} {target}")
            edges[key].add(target)
        # Related terms are associations, not prerequisites.
        ordering.add(key, *(edges[key] - set(row.get("related", []))))
    list(ordering.static_order())
    for row in index.values():
        _check_semantics(row, index, edges)
    return index


def duplicate_candidates(records):
    """Flag equal labels/aliases or equivalent payloads across distinct semantic IDs."""
    buckets = defaultdict(set)
    for row in records:
        for label in [row.get("label", ""), *row.get("aliases", [])]:
            if label.strip():
                buckets[(row.get("dimension"), label.strip().casefold())].add(row["id"])
        payload = {k: v for k, v in row.items() if k not in
                   {"id", "version", "origin", "rights", "review_state", "supersedes", "change_reason"}}
        buckets[(row["kind"], stable_hash(payload))].add(row["id"])
    return sorted({tuple(sorted(ids)) for ids in buckets.values() if len(ids) > 1})
