"""Regression coverage for the standalone, pinned consultation edition."""
from hashlib import sha256
import json

import pytest

from knowledge_foundry.applications.contributors import published_catalog as catalog
from knowledge_foundry.reasoning_foundry.contracts import pin_records, record_key
from knowledge_foundry.shared.hashing import stable_hash
from knowledge_foundry.storage.accounts import Accounts
from knowledge_foundry.storage.contributions import Contributions
from knowledge_foundry.storage.foundry import grant_role


def write_pinned(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))
    return sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("parent", ["archive/reasoning-foundry", "reasoning-foundry/tax-law"])
def test_historical_lot_is_never_an_installed_edition(tmp_path, parent):
    artifacts = tmp_path / "artifacts"
    runs = artifacts / "reasoning-foundry"
    folder = artifacts / parent / "20261210-t3-cases-001"
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text("historical input")
    assert catalog.installed_case_edition(runs) is None


def test_local_catalog_starts_without_historical_lots_and_preserves_permissions(tmp_path, monkeypatch):
    store = tmp_path / "existing.sqlite3"
    accounts = Accounts(store)
    accounts.add("admin@example.invalid", "Admin", "disposable test password", admin=True)
    accounts.add("other@example.invalid", "Other", "disposable test password")
    accounts.add("local@example.invalid", "Local contributor", "disposable test password")
    Contributions(store)
    assert catalog.installed_foundry(tmp_path, store, None) is None
    runs = tmp_path / "artifacts/reasoning-foundry"
    assert catalog.installed_foundry(tmp_path, store, "https://shared.example") is None
    pilot = runs / "tax-law-pilot-2"
    folder = pilot / catalog.CASE_EDITION
    sources = pilot / catalog.SOURCE_EDITION
    original = sources / "originals/test.xml"
    original.parent.mkdir(parents=True)
    original.write_text("<texte>Texte fiscal.</texte>")
    source_pin, passage_pin = "src-test@1", "p-test.1@1"
    excerpt = "Texte fiscal."
    excerpt_hash = sha256(excerpt.encode()).hexdigest()
    edition = {"edition": "Fixture", "edition_id": "TEST", "register_key": "test",
               "sha256": sha256(original.read_bytes()).hexdigest(), "uri": "https://example.invalid/test",
               "publisher": "Publisher", "authority": "Législation", "reuse": "fr-lo",
               "from_inclusive": "2024-01-01", "until_exclusive": None}
    editions = {source_pin: edition}
    excerpts = {passage_pin: {"source": source_pin, "excerpt": excerpt,
                              "locator": "bloc 1", "sha256": excerpt_hash}}
    register = {"editions": {"test": {**edition, "edition": "TEST", "file": "originals/test.xml",
                                        "passages": {"1": excerpt_hash}}}}
    raw_case = {"id": "P2-MF-01.1", "version": 1, "group": "P2-MF-01.1", "split": "train",
                "variant_of": None, "sujet": "Régime mère-fille", "task_id": "MF-01",
                "difficulty_level": "facile", "evidence_sha256": stable_hash([editions, excerpts]),
                "input": {"task": "Régime mère-fille — Fixture. Quelle conclusion ?", "facts": [],
                          "sources": [source_pin]}}
    case_pin = record_key(raw_case)
    raw_reference = {"id": "reviewer-reference", "version": 1, "scenario": case_pin,
                     "decisions": ["Résultat"], "passages": [passage_pin]}
    ref_pin = record_key(raw_reference)
    explanation = {
        "id": "explanation", "version": 1, "scenario": case_pin, "reference": ref_pin,
        "steps": [{"id": "s1", "action": "Lire", "output": "Résultat", "facts": [],
                   "passages": [passage_pin], "depends_on": []}],
    }
    review_decision = {"targets": pin_records([raw_case, raw_reference, explanation]),
                       "decision": "accepted", "independent": True, "blind_batch": "MF", "position": 1,
                       "comparison": "Fixture review."}
    reviewed = [{"case": raw_case, "answer": raw_reference, "explanation": explanation,
                 "editions": editions, "excerpts": excerpts, "review": review_decision}]
    reviewed_file = folder / "train.reviewed.json"
    monkeypatch.setattr(catalog, "CASE_SELECTION", {case_pin: "Fixture"})
    monkeypatch.setattr(catalog, "CASE_EDITION_SHA256", write_pinned(reviewed_file, reviewed))
    monkeypatch.setattr(catalog, "SOURCE_EDITION_SHA256", write_pinned(sources / "source-register.v1.json", register))
    # The consultation loader must never try to open these splits.
    (folder / "validation.reviewed.json").write_text("invalid validation data")
    (folder / "sealed-evaluation").mkdir()
    (folder / "sealed-evaluation/test.reviewed.json").write_text("invalid sealed data")
    scenario = raw_case | {"kind": "scenario", "label": "Fixture",
                           "typology": ["ty-p2-droit-fiscal@1", "ty-fisc-s-p2-mf@1", "ty-p2-mf-01@1"]}
    reference = raw_reference | {"kind": "reference"}
    decision = review_decision | {"date": "2026-12-18"}
    admin = {"id": 1, "admin": True}
    active = catalog.installed_foundry(tmp_path, store, None)
    try:
        combined = active.summary(admin)
        digest = combined["base_sha256"]
        assert combined["dispositions"] == []
        assert {r["pin"] for r in combined["records"] if r["kind"] == "scenario"} == {catalog.FISCAL_PREFIX + case_pin}
        assert active.record(admin, catalog.FISCAL_PREFIX + passage_pin)["record"]["excerpt"] == excerpt
        key = catalog.FISCAL_PREFIX + record_key(scenario)
        projected = {row["pin"]: row for row in combined["case_catalog"]["cases"]}
        assert projected[key]["kind"] == "case"
        assert projected[key]["origin"]["sha256"] == stable_hash(scenario)
        for retired in ("fiscal/df-01a@1", "d-773ef9c92aad@1", "r-773ef9c92aad@1", "t-773ef9c92aad@1"):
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
    original.write_text("changed original")
    with pytest.raises(ValueError, match="Original fiscal incorrect"):
        catalog.installed_case_edition(runs)
    original.write_text("<texte>Texte fiscal.</texte>")
    reviewed_file.write_text("[]")
    with pytest.raises(ValueError, match="incorrect"):
        catalog.installed_case_edition(runs)
    review_decision["decision"] = "pending"
    monkeypatch.setattr(catalog, "CASE_EDITION_SHA256", write_pinned(reviewed_file, reviewed))
    with pytest.raises(ValueError, match="Relecture fiscale incomplète"):
        catalog.installed_case_edition(runs)
    review_decision["decision"] = "accepted"
    raw_case["split"] = "test"
    review_decision["targets"] = pin_records([raw_case, raw_reference, explanation])
    monkeypatch.setattr(catalog, "CASE_EDITION_SHA256", write_pinned(reviewed_file, reviewed))
    with pytest.raises(ValueError, match="Relecture fiscale incomplète"):
        catalog.installed_case_edition(runs)
