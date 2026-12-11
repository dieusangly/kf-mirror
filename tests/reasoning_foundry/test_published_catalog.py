"""Regression coverage for the standalone, pinned consultation edition."""
from hashlib import sha256
import json

import pytest

from knowledge_foundry.applications.contributors import published_catalog as catalog
from knowledge_foundry.applications.contributors.case_catalog import project_cases
from knowledge_foundry.reasoning_foundry.contracts import pin_records, record_key
from knowledge_foundry.shared.hashing import stable_hash
from knowledge_foundry.storage.accounts import Accounts
from knowledge_foundry.storage.contributions import Contributions
from knowledge_foundry.storage.foundry import grant_role


def write_edition(folder, files):
    for name, value in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))
    raw = json.dumps({"files": {name: sha256((folder / name).read_bytes()).hexdigest() for name in files}}).encode()
    (folder / "manifest.json").write_bytes(raw)
    return sha256(raw).hexdigest()


@pytest.mark.parametrize("parent", ["archive/reasoning-foundry", "reasoning-foundry/tax-law"])
def test_historical_lot_is_never_an_installed_edition(tmp_path, parent):
    artifacts = tmp_path / "artifacts"
    runs = artifacts / "reasoning-foundry"
    folder = artifacts / parent / "20261207-t3-001"
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text("historical input")
    assert catalog.installed_case_edition(runs) is None


def test_local_catalog_starts_without_historical_lots_and_preserves_permissions(tmp_path, monkeypatch, fixture):
    store = tmp_path / "existing.sqlite3"
    accounts = Accounts(store)
    accounts.add("admin@example.invalid", "Admin", "disposable test password", admin=True)
    accounts.add("other@example.invalid", "Other", "disposable test password")
    accounts.add("local@example.invalid", "Local contributor", "disposable test password")
    Contributions(store)
    assert catalog.installed_foundry(tmp_path, store, None) is None
    runs = tmp_path / "artifacts/reasoning-foundry"
    assert catalog.installed_foundry(tmp_path, store, "https://shared.example") is None
    rows, _ = fixture.catalog()
    scenario = next(r for r in rows if r["kind"] == "scenario")
    reference = {"id": "reviewer-reference", "version": 1, "kind": "reference"}
    admin = {"id": 1, "admin": True}
    reference["scenario"] = record_key(scenario)
    ref_pin = record_key(reference)
    explanation = {
        "id": "explanation", "version": 1, "scenario": record_key(scenario), "reference": ref_pin,
        "steps": [{"id": "s1", "action": "Lire", "output": "Résultat", "facts": [], "passages": [], "depends_on": []}],
    }
    targets = pin_records([scenario, reference, explanation])
    decision = {"id": "review", "version": 1, "target": ref_pin, "targets": targets,
                "decision": "accepted", "role": "independent_reviewer"}
    lineage = [{"scenario": record_key(scenario), "reference": ref_pin, "explanation": record_key(explanation),
                "sha256": stable_hash(scenario), "reference_sha256": stable_hash(reference),
                "explanation_sha256": stable_hash(explanation), "decision": record_key(decision),
                "decision_sha256": stable_hash(decision), "group": scenario["group"], "split": "dev"}]
    folder = runs / "tax-law" / catalog.CASE_EDITION
    files = {
        "case-catalog.json": project_cases([scenario], lineage, catalog.CASE_EDITION, prefix=catalog.FISCAL_PREFIX),
        "records.json": [scenario], "answers.json": [reference], "explanations.json": [explanation],
        "review/decisions.json": [decision], "lineage.json": lineage, "source-pins.json": {},
    }
    monkeypatch.setattr(catalog, "CASE_EDITION_SHA256", write_edition(folder, files))
    active = catalog.installed_foundry(tmp_path, store, None)
    try:
        combined = active.summary(admin)
        digest = combined["base_sha256"]
        assert combined["dispositions"] == []
        assert {r["pin"] for r in combined["records"]} == {catalog.FISCAL_PREFIX + record_key(scenario)}
        key = catalog.FISCAL_PREFIX + record_key(scenario)
        projected = {row["pin"]: row for row in combined["case_catalog"]["cases"]}
        assert projected[key]["kind"] == "case"
        assert projected[key]["origin"]["sha256"] == stable_hash(scenario)
        for retired in ("d-773ef9c92aad@1", "r-773ef9c92aad@1", "t-773ef9c92aad@1"):
            with pytest.raises(KeyError):
                active.record(admin, retired)
        admin_scenario = active.record(admin, key)
        assert admin_scenario["record"] == scenario
        assert "explanation" not in admin_scenario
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
        assert reviewer_scenario["explanation"] == explanation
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
            answer_key: {"lot": catalog.CASE_EDITION, "sha256": stable_hash(reference)}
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
    assert catalog.installed_foundry(tmp_path, store, "https://shared.example") is None
    reopened = catalog.installed_foundry(tmp_path, store, None, account_access=True)
    try:
        assert reopened.summary(admin)["base_sha256"] == digest
        assert any(row["id"] == receipt["id"] for row in reopened.summary(admin)["receipts"])
        contributor = {"id": 3, "admin": False}
        assert reopened.summary(contributor)["answer_feedback"]
        details = reopened.record(contributor, key)
        assert details["answer"] == reference and details["explanation"] == explanation
        assert details["answer_review"] == decision and not details["reviewer_access_required"]
        assert reopened.record(contributor, answer_key)["record"] == reference
        deposit = reopened.change(contributor, "submit", review, demonstration=True)
        assert deposit["status"] == "recorded"
        saved = reopened.summary(contributor)["receipts"]
        assert len(saved) == 1 and saved[0]["user_id"] == contributor["id"]
        assert saved[0]["metadata"]["published_links"] == {
            answer_key: {"lot": catalog.CASE_EDITION, "sha256": stable_hash(reference)}
        }
        with pytest.raises(PermissionError):
            reopened.change(contributor, "mode", {"mode": "production"}, demonstration=True)
        for outsider in ({}, {"id": 999, "admin": False}):
            with pytest.raises(PermissionError):
                reopened.summary(outsider)
            with pytest.raises(PermissionError):
                reopened.record(outsider, answer_key)
    finally:
        reopened.store.close()
    (folder / "answers.json").write_text("[]")
    with pytest.raises(ValueError, match="incorrect"):
        catalog.installed_case_edition(runs)
    decision["decision"] = "pending"
    lineage[0]["decision_sha256"] = stable_hash(decision)
    monkeypatch.setattr(catalog, "CASE_EDITION_SHA256", write_edition(folder, files))
    with pytest.raises(ValueError, match="Relecture fiscale incomplète"):
        catalog.installed_case_edition(runs)
