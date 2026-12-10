"""Regression coverage for composing the local browse inventory with an existing workspace."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

import pytest

from knowledge_foundry.applications.contributors import published_catalog as catalog
from knowledge_foundry.applications.contributors.foundry import Foundry
from knowledge_foundry.reasoning_foundry.contracts import pin_records, record_key
from knowledge_foundry.shared.hashing import stable_hash
from knowledge_foundry.storage.accounts import Accounts
from knowledge_foundry.storage.contributions import Contributions
from knowledge_foundry.storage.foundry import grant_role


@pytest.mark.parametrize("archived", [False, True])
def test_only_pinned_browse_rows_are_loaded(tmp_path, monkeypatch, fixture, archived):
    rows, _ = fixture.catalog()
    scenario = next(r for r in rows if r["kind"] == "scenario")
    reference = {"id": "reviewer-reference", "version": 1, "kind": "reference"}
    typology = next(r for r in rows if r["kind"] == "typology")
    release = {"records": pin_records([scenario, typology])}
    runs = tmp_path / "artifacts/reasoning-foundry"
    assert catalog.fiscal_browse_records(runs, []) == {}
    parent = runs.parent / "archive/reasoning-foundry" if archived else runs / "tax-law"
    folder = parent / catalog.FISCAL_RUN / "catalog/releases/expansion"
    folder.mkdir(parents=True)
    (folder / "release.json").write_text(json.dumps(release))
    monkeypatch.setattr(catalog, "FISCAL_BROWSE_SHA256", stable_hash(release))
    with closing(sqlite3.connect(folder / "contributors.sqlite3")) as db, db:
        db.execute("CREATE TABLE rf_records (pin TEXT PRIMARY KEY, body TEXT)")
        db.executemany("INSERT INTO rf_records VALUES (?,?)",
                       [(record_key(r), json.dumps(r)) for r in (scenario, reference)])
    assert catalog.fiscal_browse_records(runs, [typology]) == {
        record_key(typology): typology, record_key(scenario): scenario}
    with closing(sqlite3.connect(folder / "contributors.sqlite3")) as db, db:
        db.execute("UPDATE rf_records SET body=? WHERE pin=?", (json.dumps(reference), record_key(scenario)))
    with pytest.raises(ValueError, match="content pin"):
        catalog.fiscal_browse_records(runs, [typology])
    release["records"].update(pin_records([reference]))
    (folder / "release.json").write_text(json.dumps(release))
    with pytest.raises(ValueError, match="Empreinte"):
        catalog.fiscal_browse_records(runs, [typology])


def test_local_catalog_keeps_existing_store_and_permissions(tmp_path, monkeypatch, fixture):
    store = tmp_path / "existing.sqlite3"
    accounts = Accounts(store)
    accounts.add("admin@example.invalid", "Admin", "disposable test password", admin=True)
    accounts.add("other@example.invalid", "Other", "disposable test password")
    Contributions(store)
    assert catalog.installed_foundry(tmp_path, store, None) is None
    runs = tmp_path / "artifacts/reasoning-foundry"
    (runs / catalog.CANDIDATE).mkdir(parents=True)
    (runs / catalog.CANDIDATE / "manifest.json").touch()
    assert catalog.installed_foundry(tmp_path, store, "https://shared.example") is None
    rows, base = fixture.catalog()
    # Existing seed + local immutable release may legitimately use the same canonical ID.
    scenario = next(r for r in rows if r["kind"] == "scenario")
    reference = {"id": "reviewer-reference", "version": 1, "kind": "reference"}
    root = tmp_path
    # The fixture's source paths must resolve during the normal startup.
    for source in (r for r in rows if r["kind"] == "source"):
        target = root / source["path"]
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes((Path(fixture.FIXTURE) / source["path"]).read_bytes())
    original = Foundry(store, rows, base, root)
    admin = {"id": 1, "admin": True}
    digest = original.summary(admin)["base_sha256"]
    original.store.close()
    monkeypatch.setattr(catalog, "read_catalog", lambda root: (rows, base, [], {}))
    monkeypatch.setattr(catalog, "read_b3_case_lineage", lambda root: [])
    monkeypatch.setattr(catalog, "read_typology_candidates", lambda root: [])
    monkeypatch.setattr(catalog, "fiscal_browse_records", lambda root, seeds: {record_key(scenario): scenario})
    reference["scenario"] = record_key(scenario)
    ref_pin = record_key(reference)
    decision = {"target": ref_pin, "decision": "accepted", "role": "independent_reviewer"}
    folder = runs.parent / "archive/reasoning-foundry" / catalog.FISCAL_RUN
    files = {
        "case-catalog.json": catalog.project_cases([scenario], [], catalog.FISCAL_RUN, prefix=catalog.FISCAL_PREFIX),
        "review/references.json": [reference],
        "review/releases/expansion/release.json": {"records": pin_records([scenario, reference])},
        "review/releases/pilot/reviews.json": [decision],
        "review/releases/expansion/reviews.json": [],
    }
    for name, value in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))
    raw = json.dumps({"files": {name: sha256((folder / name).read_bytes()).hexdigest() for name in files}}).encode()
    (folder / "manifest.json").write_bytes(raw)
    monkeypatch.setattr(catalog, "FISCAL_MANIFEST_SHA256", sha256(raw).hexdigest())
    active = catalog.installed_foundry(root, store, None)
    try:
        combined = active.summary(admin)
        assert combined["base_sha256"] == digest
        key = catalog.FISCAL_PREFIX + record_key(scenario)
        projected = {row["pin"]: row for row in combined["case_catalog"]["cases"]}
        assert projected[key]["kind"] == "case"
        assert projected[key]["origin"]["sha256"] == stable_hash(scenario)
        assert {key, record_key(scenario)} <= {r["pin"] for r in combined["records"]}
        admin_scenario = active.record(admin, key)
        assert admin_scenario["record"] == scenario
        assert "answer" not in admin_scenario
        assert admin_scenario["reviewer_access_required"]
        answer_key = catalog.FISCAL_PREFIX + ref_pin
        assert answer_key not in {r["pin"] for r in combined["records"]}
        with pytest.raises(KeyError):
            active.record(admin, answer_key)
        review = dict(category="positive_review", targets=[answer_key],
                      requested_change="Check the published passage.", rationale="Fixture review.",
                      sensitivity="synthetic", rights_status="unresolved")
        with pytest.raises(PermissionError):
            active.change(admin, "submit", review, demonstration=True)
        grant_role(store, "admin@example.invalid", "independent_reviewer")
        entries = {r["pin"]: r for r in active.summary(admin)["records"]}
        assert entries[answer_key]["typology"] == entries[key]["typology"]
        reviewer_scenario = active.record(admin, key)
        assert reviewer_scenario["answer"] == active.record(admin, answer_key)["record"] == reference
        assert reviewer_scenario["answer_review"] == decision
        assert not reviewer_scenario["reviewer_access_required"]
        # A demo receipt must stay a demo receipt, even when the existing store is in Production.
        active.change(admin, "mode", {"mode": "production"})
        with pytest.raises(PermissionError):
            active.change(admin, "mode", {"mode": "demonstration"}, demonstration=True)
        receipt = active.change(admin, "submit", review, demonstration=True)
        assert receipt["status"] == "recorded"
        summary = active.summary(admin)
        assert summary["base_sha256"] == digest
        assert summary["mode"] == "production"
        saved = next(r for r in summary["receipts"] if r["id"] == receipt["id"])
        assert saved["metadata"]["targets"] == [answer_key]
        assert saved["metadata"]["published_links"] == {
            answer_key: {"lot": catalog.FISCAL_RUN, "sha256": stable_hash(reference)}
        }
        with pytest.raises(ValueError, match="Promotion"):
            active.change(admin, "promote", receipt | {"reason": "Not allowed"})
        with pytest.raises(ValueError, match="périmé"):
            active.change(admin, "submit", review | {"targets": [answer_key + "0"]}, demonstration=True)
        source = active.change(admin, "submit", review | {
            "category": "new_source", "targets": [], "source": {
                "mode": "url", "url": "https://example.invalid/fixture", "title": "Fixture",
                "issuer": "Publisher", "version": "2026", "language": "fr",
            },
        }, demonstration=True)
        assert source["status"] == "recorded"
        unauthorized = {"id": 2, "admin": False}
        with pytest.raises(PermissionError):
            active.summary(unauthorized)
        with pytest.raises(PermissionError):
            active.record(unauthorized, key)
        grant_role(store, "other@example.invalid", "internal")
        grant_role(store, "other@example.invalid", "expert")
        assert answer_key in {r["pin"] for r in active.summary(unauthorized)["records"]}
        assert active.record(unauthorized, key)["answer"] == reference
        assert active.record(unauthorized, answer_key)["record"] == reference
    finally:
        active.store.close()
    shared = catalog.installed_foundry(root, store, "https://shared.example")
    try:
        assert all(not r.get("catalog_prefix") for r in shared.summary(admin)["records"])
    finally:
        shared.store.close()
    (folder / "review/references.json").write_text("[]")
    with pytest.raises(ValueError, match="Empreinte"):
        catalog.fiscal_review_records(runs, {record_key(scenario): scenario})
