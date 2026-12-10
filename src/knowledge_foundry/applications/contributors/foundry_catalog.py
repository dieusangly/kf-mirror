"""Read the pinned internal review inventory and its observable solver receipts."""

import json

from knowledge_foundry.reasoning_foundry.contracts import dependencies, pin_records, record_key, validate_records
from knowledge_foundry.reasoning_foundry.extensions import RIGHTS, envelope
from knowledge_foundry.shared.hashing import file_hash
from knowledge_foundry.shared.paths import REPOSITORY_ROOT

CANDIDATE = "20261129-verification-001"
DIGEST = "15c5c0b0996ce49591835c1d394395b7fd40d8700dbe681d9c84d29bed1ceca8"


def read_typology_candidates(root=REPOSITORY_ROOT):
    rows = json.loads((root / "config/reasoning-foundry-typology-candidates.json").read_bytes())
    validate_records(rows)
    if any(row["kind"] != "typology" or row["review_state"] != "candidate" for row in rows):
        raise ValueError("Le registre de propositions requiert des typologies candidates.")
    return rows


def _catalog_files(root):
    runs = root / "artifacts/reasoning-foundry"
    verified = runs / CANDIDATE

    def checked(path, digest):
        if file_hash(path) != digest:
            raise ValueError(f"Empreinte incorrecte · {path.name}")
        return path

    manifest = json.loads(checked(verified / "manifest.json", DIGEST).read_bytes())
    manifests = {verified: manifest}

    def load(name, file):
        folder = runs / f"20261129-{name}-001"
        if folder not in manifests:
            path = folder / "manifest.json"
            digest = manifest["entrees"][str(path.relative_to(root))]
            manifests[folder] = json.loads(checked(path, digest).read_bytes())
        path = checked(folder / file, manifests[folder]["fichiers"][file])
        return path.read_bytes()

    return load


def read_b3_case_lineage(root=REPOSITORY_ROOT):
    return json.loads(_catalog_files(root)("dossiers", "lignees.json"))


def read_catalog(root=REPOSITORY_ROOT):
    load = _catalog_files(root)
    rows = []
    for stage, names in (
        ("decouverte", ["modele"]),
        ("dossiers", ["scenarios", "references-candidates", "revisions", "revues"]),
        ("trajectoires", ["passages", "trajectoires"]),
        ("verification", ["capacites", "jugements"]),
    ):
        for name in names:
            rows.extend(json.loads(load(stage, name + ".json")))
    # B5 dispositions link to the answers selected at B3. Check that the review
    # workspace still uses those exact versions, including corrected references.
    selected = json.loads(load("dossiers", "references-revues.json"))
    dispositions = json.loads(load("verification", "dispositions.json"))
    if {(d["scenario"], d["reference"], d["revue"]) for d in dispositions} != {
        (r["scenario"], r["reference"], r["revue"]) for r in selected if r["decision"] == "accepted"
    }:
        raise ValueError("Le catalogue ne correspond pas à la sélection relue B3.")
    observations = {}
    for d in dispositions:
        name = "dossiers/" + d["scenario"].split("@")[0] + "/evenements.jsonl"
        items = [json.loads(line) for line in load("trajectoires", name).splitlines()]
        observations[d["trajectoire"]] = [
            {k: item[k] for k in ("id", "command", "exit_code", "aggregated_output")}
            for event in items
            if event["type"] == "item.completed" and (item := event["item"])["type"] == "command_execution"
        ]
    # Current documentary versions form a review inventory. Keep earlier versions resolvable.
    latest = {}
    for row in sorted(rows, key=lambda r: r["version"]):
        latest[row["id"]] = row
    current = {record_key(row): row for row in latest.values()}
    # Some historical reviews still describe superseded references. Keep them in
    # history and exclude their dependents from the current engineering snapshot.
    while obsolete := {
        key
        for key, row in current.items()
        if any(dep not in current and dep != row.get("supersedes") for dep, _ in dependencies(row))
    }:
        for key in obsolete:
            del current[key]
    base = envelope(
        "release",
        "vigilance-interne",
        "Documentary inventory " + DIGEST,
        RIGHTS,
        records=pin_records(current.values()),
        inputs={},
        base=None,
        reviews=[],
        judgments=[record_key(r) for r in rows if r["kind"] == "judgment"],
        rights_decision="Ingénierie et revue internes · expertise humaine en attente",
        authorized_by="B5 internal documentary gate",
        timestamp="2026-11-29T00:00:00Z",
        mode="production",
        use="engineering",
        supersessions=[],
        split_groups=sorted({r["group"] for r in rows if r["kind"] == "scenario"}),
    )
    return rows, base, dispositions, observations
