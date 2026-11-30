from copy import deepcopy
import json

import pytest
from jsonschema import ValidationError

from knowledge_foundry.reasoning_foundry.contracts import pin_records, record_key, validate_records
from knowledge_foundry.reasoning_foundry.extensions import (
    ContractSession, DISCOVER, REQUIRED, REVIEW, SCENARIOS, VERIFY, stable_hash,
)


@pytest.fixture
def context(fixture):
    rows, base = fixture.catalog()
    bulletin, payload = fixture.extension_inputs(rows)
    concurrent = {**base, "id": "concurrent-release", "base": record_key(base)}
    ledger = ContractSession([*rows, base, concurrent, bulletin], record_key(base), fixture.GRANTS,
                             originals=fixture.FIXTURE, clock=lambda: fixture.TIME)
    return ledger, base, payload


def options(fixture, proposal, *, inputs, operations, outputs):
    return dict(contributions=[proposal], inputs=inputs, operations=operations, outputs=outputs, scope=fixture.SCOPE,
                rationale="Targeted fixture check", exclusions=["unrelated records"], gaps=[], required_review=["review"],
                budget={"max_calls": 0, "max_cost_usd": 0}, access="listed local files")


def scoped_payload(payload, category):
    targets = {"revised_source": ["parcel-policy@1"], "trajectory_correction": ["parcel-trace@1"],
               "scenario_correction": ["parcel-a.en@1"], "knowledge_correction": ["inspection-rule@1"],
               "positive_review": ["parcel-a.en@1"], "negative_review": ["parcel-a.en@1"]}
    return {**payload, "category": category, "targets": targets.get(category, []),
            "inputs": payload["inputs"] if category in {"new_source", "revised_source"} else ["parcel-topic@1"]}


def make_request(f, context, category="topic", operations=(DISCOVER,), outputs=None):
    ledger, base, payload = context
    ledger.configure(f.ADMIN, "production")
    payload = scoped_payload(payload, category)
    key = ledger.submit(f.EXPERT, "submission", payload)
    admitted = ledger.qualify(f.ADMIN, key, "admitted", "Cleared synthetic input.")
    args = options(f, admitted, inputs=payload["inputs"] + payload["targets"], operations=list(operations),
                   outputs={"new-topic": "typology"} if outputs is None else outputs)
    return ledger.authorize(f.ADMIN, "request", **args)


@pytest.mark.parametrize("category", REQUIRED)
def test_history_only_all_kinds(fixture, context, category):
    session, base, payload = context
    original = stable_hash(base)
    key = session.submit(fixture.EXPERT, "demo", scoped_payload(payload, category))
    assert session.get(key)["original_mode"] == "demonstration"
    event, = session.history
    assert (event["subject"], event["original_mode"], event["actor"], event["status"], event["linked"]) == (
        key, "demonstration", "2", "recorded", [])
    args = options(fixture, key, inputs=payload["inputs"], operations=[], outputs={})
    forbidden = [lambda: session.authorize(fixture.ADMIN, "req", **args),
                 lambda: session.promote(fixture.ADMIN, key, "promoted"),
                 lambda: session.export_request(fixture.ADMIN, key),
                 lambda: session.execution(fixture.ADMIN, key, "running"),
                 lambda: session.receive(fixture.ADMIN, {"request": key}, []),
                 lambda: session.validate_release(fixture.ADMIN, key, base)]
    for action in forbidden:
        with pytest.raises(PermissionError, match="Production"):
            action()
    assert session.history == [event] and stable_hash(session.get(record_key(base))) == original


def test_mode_switch_promotion_and_ownership(fixture, context):
    session, _, payload = context
    with pytest.raises(ValueError, match="unexpected"):
        session.submit(fixture.EXPERT, "injected", {**payload, "original_mode": "production"})
    key = session.submit(fixture.EXPERT, "one", payload)
    with pytest.raises(ValueError, match="already exists"):
        session.submit(fixture.EXPERT, "one", payload)
    with pytest.raises(PermissionError):
        session.configure(fixture.EXPERT, "production")
    session.configure(fixture.ADMIN, "production")
    assert [e["transition"] for e in session.history] == ["submit", "configure"]
    with pytest.raises(ValueError):
        session.qualify(fixture.ADMIN, key, "admitted", "bypass")
    with pytest.raises(PermissionError):
        session.promote(fixture.EXPERT, key, "promoted")
    promoted = session.promote(fixture.ADMIN, key, "promoted")
    with pytest.raises(ValueError, match="already promoted"):
        session.promote(fixture.ADMIN, key, "dup")
    assert session.get(promoted)["promotion_of"] == [key] and not session.get(promoted)["eligible"]
    with pytest.raises(PermissionError):
        session.qualify({"id": 19}, promoted, "withdrawn", "other account")
    with pytest.raises(PermissionError):
        session.qualify(fixture.EXPERT, promoted, "admitted", "self admission")
    admitted = session.qualify(fixture.ADMIN, promoted, "admitted", "cleared")
    assert session.get(admitted)["supersedes"] == promoted
    assert session.get(key)["original_mode"] == "demonstration"


@pytest.mark.parametrize("category,operations", [
    ("new_source", [DISCOVER]), ("family", [DISCOVER, SCENARIOS]), ("problem", [SCENARIOS]),
    ("trajectory_correction", [VERIFY]), ("positive_review", [REVIEW]), ("negative_review", [REVIEW]), ("no_action", []),
])
def test_route_and_no_automatic_execution(fixture, context, category, operations):
    session, _, _ = context
    key = make_request(fixture, context, category, operations, {})
    row = session.export_request(fixture.ADMIN, key)
    assert row["operations"] == operations and row["no_generation"] == (not set(operations) - {REVIEW})
    assert session.history[-1]["status"] == "authorized"
    if not operations:
        with pytest.raises(ValueError, match="execution transition"):
            session.execution(fixture.ADMIN, key, "running")


@pytest.mark.parametrize("category,operations", [
    ("trajectory_correction", [DISCOVER, VERIFY]), ("positive_review", [SCENARIOS, REVIEW]), ("revised_source", [DISCOVER]),
])
def test_invalid_route(fixture, context, category, operations):
    with pytest.raises(ValueError, match="operation"):
        make_request(fixture, context, category, operations, {})


@pytest.mark.parametrize("fault", ["dangling", "budget", "scope", "pin", "impact", "base", "output_kind", "actor"])
def test_result_rejection_is_atomic(fixture, context, fault):
    ledger, base, _ = context
    key = make_request(fixture, context)
    ledger.execution(fixture.ADMIN, key, "running")
    topic = {**ledger.get("parcel-topic@1"), "id": "new-topic"}
    if fault == "dangling":
        topic["parents"] = ["missing@1"]
    if fault == "scope":
        topic["impact_scope"] = {**fixture.SCOPE, "jurisdiction": "different"}
    if fault == "output_kind":
        topic = {**ledger.get("parcel-policy@1"), "id": "new-topic"}
    result = fixture.draft_delta(ledger, key, [topic])
    if fault == "budget":
        result["run"]["calls"] = 1
    if fault == "pin":
        topic["label"] = "modified after pin"
    if fault == "impact":
        result["impact"]["unchanged"] = []
    if fault == "base":
        result["base_sha256"] = "0" * 64
    actor = fixture.EXPERT if fault == "actor" else fixture.ADMIN
    before = ledger.history
    with pytest.raises((ValueError, PermissionError, ValidationError)):
        ledger.receive(actor, result, [topic])
    assert before == ledger.history and base == ledger.get(record_key(base))
    with pytest.raises(KeyError):
        ledger.get("new-topic@1")


def test_staged_review_and_release_preflight(fixture, context):
    session, base, _ = context
    key = make_request(fixture, context)
    session.configure(fixture.ADMIN, "demonstration")
    with pytest.raises(PermissionError):
        session.export_request(fixture.ADMIN, key)
    session.configure(fixture.ADMIN, "production")
    with pytest.raises(ValueError, match="recheck"):
        session.export_request(fixture.ADMIN, key)
    session.recheck(fixture.ADMIN, key)
    session.execution(fixture.ADMIN, key, "running")
    addition = {**session.get("parcel-topic@1"), "id": "new-topic", "label": "New topic"}
    result = fixture.draft_delta(session, key, [addition])
    assert session.receive(fixture.ADMIN, result, [addition]) == "pending_review"
    assert session.receive(fixture.ADMIN, result, [addition]) == "already_received"
    with pytest.raises(ValueError, match="conflicting"):
        session.receive(fixture.ADMIN, {**result, "limitations": ["different"]}, [addition])
    release = {**base, "id": "next-edition", "base": record_key(base), "records": {**base["records"], **pin_records([addition])},
               "inputs": pin_records([result]), "authorized_by": "1"}
    with pytest.raises(ValueError, match="version-bound review"):
        session.validate_release(fixture.ADMIN, key, release)
    release["reviews"] = [session.review(fixture.EXPERT, "fixture-review", target=record_key(addition),
                                         decision="accepted", reason="Synthetic acceptance control only.")]
    with pytest.raises(PermissionError):
        session.validate_release(fixture.EXPERT, key, release)
    assert session.validate_release(fixture.ADMIN, key, release) == stable_hash(release)
    assert base == session.get(record_key(base))
    with pytest.raises(KeyError):
        session.get(record_key(release))  # Preflight has no publication side effect.
    with pytest.raises((PermissionError, ValueError)):
        session.validate_release(fixture.ADMIN, key, {**release, "use": "training"})
    session.refresh_base("concurrent-release@1")
    with pytest.raises(ValueError, match="stale base"):
        session.receive(fixture.ADMIN, result, [addition])
    with pytest.raises(ValueError, match="stale base"):
        session.validate_release(fixture.ADMIN, key, release)


@pytest.mark.parametrize("close", ["cancelled", "withdrawn"])
def test_closed_authorization(fixture, context, close):
    ledger, _, _ = context
    key = make_request(fixture, context)
    if close == "cancelled":
        ledger.execution(fixture.ADMIN, key, close)
    else:
        ledger.qualify(fixture.EXPERT, ledger.get(key)["contributions"][0], close, "withdraw request")
    with pytest.raises(ValueError):
        ledger.export_request(fixture.ADMIN, key)


@pytest.mark.parametrize("field,value", [("sensitivity", "restricted"), ("rights", {"basis": "unknown", "status": "unresolved", "allowed_uses": ["engineering"]})])
def test_clearance_before_admission(fixture, context, field, value):
    ledger, _, payload = context
    ledger.configure(fixture.ADMIN, "production")
    key = ledger.submit(fixture.EXPERT, "private-input", {**payload, field: value})
    with pytest.raises(PermissionError, match="clearance"):
        ledger.qualify(fixture.ADMIN, key, "admitted", "uncleared")


def test_impact_and_unchanged_base(fixture):
    rows, base = fixture.catalog()
    before = deepcopy(base)
    data = fixture.extension(rows, base)
    impact = data["result.json"]["impact"]
    assert "inspection-rule@1" in impact["direct"] and "quote-judgment@1" in impact["transitive"]
    assert "parcel-family@1" in impact["possible"] and impact["unchanged"] == ["remote-family@1"]
    assert base == before
    validate_records([*rows, base, *data["inputs.json"], *data["contributions.json"], data["mode.json"],
                      data["request.json"], *data["changes.json"], data["result.json"], *data["history.json"]])


def test_initial_request_uses_trusted_empty_base_and_admitted_original(fixture):
    rows, base = fixture.catalog()
    genesis = {**base, "id": "empty-release", "records": {}, "inputs": {}, "judgments": [], "split_groups": []}
    ledger = ContractSession([rows[0], genesis], record_key(genesis), fixture.GRANTS, originals=fixture.FIXTURE)
    ledger.configure(fixture.ADMIN, "production")
    args = options(fixture, None, inputs=[record_key(rows[0])], operations=[DISCOVER], outputs={"term": "vocabulary"})
    key = ledger.authorize(fixture.ADMIN, "initial-request", **{**args, "contributions": [], "path": "initial"})
    assert ledger.export_request(fixture.ADMIN, key)["inputs"] == pin_records([rows[0]])


def test_invalid_mode_cannot_change_policy(fixture, context):
    ledger, _, _ = context
    with pytest.raises(ValidationError):
        ledger.configure(fixture.ADMIN, "untrusted")
    assert ledger.mode == "demonstration" and ledger.history == []


def test_source_edition_and_historical_scope(fixture):
    from knowledge_foundry.reasoning_foundry.extensions import dependency_impact

    rows, base = fixture.catalog()
    source = rows[0]
    old = deepcopy(next(r for r in rows if r["kind"] == "typology"))
    old.update(id="historical", impact_scope={**fixture.SCOPE, "effective_until": "2020-12-31"})
    rows.append(old)
    base["records"].update(pin_records([old]))
    index = validate_records([*rows, base])
    revised = {**source, "version": 2, "supersedes": record_key(source), "change_reason": "New edition", "edition": "2"}
    impact = dependency_impact(index, base, [], [revised], {**fixture.SCOPE, "effective_from": "2021-01-01"}, True)
    assert "parcel-policy@1" in impact["direct"] and "quote-judgment@1" in impact["transitive"]
    assert "historical@1" in impact["unchanged"] and base["records"][record_key(source)] == stable_hash(source)


def test_admitted_bulletin_and_reviewed_passage_preflight(fixture, tmp_path):
    rows, base = fixture.catalog()
    bulletin, payload = fixture.extension_inputs(rows)
    other = {**bulletin, "id": "other-edition"}
    reviewer = {"id": 3}
    grants = {**fixture.GRANTS, "3": ["independent_reviewer"]}
    ledger = ContractSession([*rows, base, bulletin, other], record_key(base), grants,
                             originals=fixture.FIXTURE, clock=lambda: fixture.TIME)
    ledger.configure(fixture.ADMIN, "production")
    payload = {**payload, "targets": [], "inputs": [record_key(bulletin), record_key(other)]}
    proposal = ledger.submit(fixture.EXPERT, "bulletin-proposal", payload)
    admitted = ledger.qualify(fixture.ADMIN, proposal, "admitted", "Synthetic originals checked.")
    args = options(fixture, admitted, inputs=payload["inputs"], outputs={"bulletin-clause": "passage"},
                   operations=[DISCOVER])
    passage = {**rows[1], "id": "bulletin-clause", "source": record_key(bulletin),
               "locator": {"element_id": "fragile", "start": 0, "end": 40},
               "excerpt": "Fragile parcels also require inspection."}
    source_review = {"purpose": "source admission check", "target": record_key(bulletin), "role": "expert"}
    passage_review = {"purpose": "quotation", "target": record_key(passage), "role": "independent_reviewer"}
    args["required_review"] = [source_review, passage_review]
    request = ledger.authorize(fixture.ADMIN, "passage-request", **args)
    ledger.export_request(fixture.ADMIN, request)
    ledger.execution(fixture.ADMIN, request, "running")
    result = fixture.draft_delta(ledger, request, [passage])
    with pytest.raises(ValueError, match="authorized review requirements"):
        ledger.receive(fixture.ADMIN, {**result, "required_review": [source_review]}, [passage])
    assert ledger.receive(fixture.ADMIN, result, [passage]) == "pending_review"
    assert ledger.receive(fixture.ADMIN, result, [passage]) == "already_received"

    selected = [*rows, bulletin, passage]
    reviews = [ledger.review(fixture.EXPERT, f"check-{row['id']}", target=record_key(row),
                             purpose="quotation", decision="accepted", reason="Fixture content checked.")
               for row in selected]
    reviews.append(ledger.review(fixture.EXPERT, "source-check", **source_review,
                                 decision="accepted", reason="Synthetic source decision."))
    release = {**base, "id": "bulletin-release", "base": record_key(base), "authorized_by": "1",
               "inputs": pin_records([result]), "records": pin_records(selected), "reviews": reviews}
    # An expert checked this exact passage. The request also requires an independent decision.
    with pytest.raises(ValueError, match="missing authorized version-bound review"):
        ledger.validate_release(fixture.ADMIN, request, release)
    reviews.append(ledger.review(reviewer, "scope-check", **{**passage_review, "purpose": "scope"},
                                 decision="accepted", reason="Separate scope check."))
    with pytest.raises(ValueError, match="missing authorized version-bound review"):
        ledger.validate_release(fixture.ADMIN, request, release)
    reviews.append(ledger.review(reviewer, "quotation-check", **passage_review,
                                 decision="accepted", reason="Checked the located text."))
    with pytest.raises(ValueError, match="unrelated content"):
        ledger.validate_release(fixture.ADMIN, request, {**release, "records": pin_records([*selected, other])})
    with pytest.raises(ValueError, match="current dependencies"):
        ledger.validate_release(fixture.ADMIN, request, {**release, "records": pin_records([*rows, passage])})
    digest = ledger.validate_release(fixture.ADMIN, request, release)
    assert digest == stable_hash(release) and ledger.get(record_key(base)) == base
    with pytest.raises(KeyError):
        ledger.get(record_key(release))
    receipt = {"request": ledger.get(request), "result": result, "reviews": [ledger.get(k) for k in reviews],
               "release": release, "preflight_sha256": digest, "base_sha256": stable_hash(base),
               "origin": "synthetic engineering preflight"}
    (tmp_path / "passage-preflight.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")


def test_review_requirement_exact_revision(fixture, context):
    session, base, payload = context
    session.configure(fixture.ADMIN, "production")
    payload = scoped_payload(payload, "topic")
    submitted = session.submit(fixture.EXPERT, "revise-topic", payload)
    admitted = session.qualify(fixture.ADMIN, submitted, "admitted", "Fixture correction.")
    args = options(fixture, admitted, inputs=payload["inputs"], outputs={"parcel-topic": "typology"},
                   operations=[DISCOVER])
    requirement = {"purpose": "classification", "target": "parcel-topic@2", "role": "expert"}
    with pytest.raises(ValueError, match="outside authorized versions"):
        session.authorize(fixture.ADMIN, "request", **{**args, "required_review": [{**requirement, "target": "parcel-topic@3"}]})
    request = session.authorize(fixture.ADMIN, "request", **{**args, "required_review": [requirement]})
    session.execution(fixture.ADMIN, request, "running")
    topic = {**session.get("parcel-topic@1"), "version": 2, "supersedes": "parcel-topic@1", "change_reason": "New label."}
    result = fixture.draft_delta(session, request, [topic])
    assert session.receive(fixture.ADMIN, result, [topic]) == "pending_review"
    old = session.review(fixture.EXPERT, "old-classification", target="parcel-topic@1", purpose="classification",
                         decision="accepted", reason="Checked the old version.")
    release = {**base, "id": "next-release", "base": record_key(base), "authorized_by": "1",
               "inputs": pin_records([result]), "reviews": [old]}
    with pytest.raises(ValueError, match="missing authorized version-bound review for parcel-topic@2"):
        session.validate_release(fixture.ADMIN, request, release)


@pytest.mark.parametrize("closed", ["cancelled", "failed", "blocked"])
def test_impact_requires_current_running_authorization(fixture, context, closed):
    session, _, _ = context
    key = make_request(fixture, context)
    def analyze(user):
        return (lambda: session.impact(user, key, []), lambda: session.impact_rationale(user, key, []))
    for check in analyze(fixture.ADMIN):
        with pytest.raises(ValueError, match="running"):
            check()
    session.execution(fixture.ADMIN, key, "running")
    for check in analyze(fixture.EXPERT):
        with pytest.raises(PermissionError, match="operator"):
            check()
    session.configure(fixture.ADMIN, "demonstration")
    for check in analyze(fixture.ADMIN):
        with pytest.raises(PermissionError, match="Production"):
            check()
    session.configure(fixture.ADMIN, "production")
    for check in analyze(fixture.ADMIN):
        with pytest.raises(ValueError, match="recheck"):
            check()
    session.recheck(fixture.ADMIN, key)
    impact, rationale = analyze(fixture.ADMIN)
    assert impact()["unchanged"] and rationale() == {}
    session.execution(fixture.ADMIN, key, closed)
    for check in analyze(fixture.ADMIN):
        with pytest.raises(ValueError, match="running"):
            check()


@pytest.mark.parametrize("fault", ["selected_rights", "release_rights", "missing_group", "extra_group"])
def test_preflight_checks_selected_rights_and_split_groups(fixture, context, fault):
    session, base, _ = context
    key = make_request(fixture, context)
    session.execution(fixture.ADMIN, key, "running")
    topic = {**session.get("parcel-topic@1"), "id": "new-topic"}
    if fault == "selected_rights":
        topic["rights"]["status"] = "unresolved"
    result = fixture.draft_delta(session, key, [topic])
    session.receive(fixture.ADMIN, result, [topic])
    review = session.review(fixture.EXPERT, "check", target=record_key(topic), decision="accepted", reason="Checked.")
    release = {**base, "id": "next", "base": record_key(base), "authorized_by": "1", "reviews": [review],
               "records": {**base["records"], **pin_records([topic])}, "inputs": pin_records([result])}
    if fault == "release_rights":
        release["rights"] = {**base["rights"], "status": "unresolved"}
    if fault == "missing_group":
        release["split_groups"] = []
    if fault == "extra_group":
        release["split_groups"] = [*base["split_groups"], "extra"]
    with pytest.raises(ValueError, match="rights outside release use|split groups"):
        session.validate_release(fixture.ADMIN, key, release)


@pytest.mark.parametrize("kind", ["reference", "source", "review"])
def test_imported_decisions_remain_provisional(fixture, context, kind):
    session, _, payload = context
    session.configure(fixture.ADMIN, "production")
    subjects = ["parcel-a.en@1", "parcel-policy@1", "inspection-clause@1"]
    payload = {**payload, "category": "case", "inputs": subjects, "targets": []}
    key = session.submit(fixture.EXPERT, "proposal", payload)
    admitted = session.qualify(fixture.ADMIN, key, "admitted", "Engineering use.")
    args = options(fixture, admitted, inputs=subjects, operations=[DISCOVER, SCENARIOS, REVIEW], outputs={"candidate": kind})
    request = session.authorize(fixture.ADMIN, "new-request", **args)
    session.execution(fixture.ADMIN, request, "running")
    if kind == "reference":
        row = json.loads((fixture.FIXTURE / "reference.json").read_bytes())
        field, claim, pending = "independent_review", "accepted", "pending"
    elif kind == "source":
        row = session.get("parcel-policy@1")
        field, claim, pending = "admission", "admitted", "proposed"
    else:
        row = fixture.envelope("review", "candidate", "fixture", payload["rights"], target=subjects[0],
                               actor="2", role="expert", mode="production", timestamp=fixture.TIME, reason="Fixture note.")
        field, claim, pending = "decision", "rejected", "pending"
    row.update(id="candidate", impact_scope=fixture.SCOPE)
    row[field] = claim
    result = fixture.draft_delta(session, request, [row])
    before = session.history
    with pytest.raises(ValueError, match="cannot issue an admission or review decision"):
        session.receive(fixture.ADMIN, result, [row])
    assert session.history == before
    row[field] = pending
    assert session.receive(fixture.ADMIN, fixture.draft_delta(session, request, [row]), [row]) == "pending_review"


@pytest.mark.parametrize("authorization", ["paired", "separate_contributions", "new_source"])
def test_preflight_supersedes_only_the_authorized_source_edition(fixture, authorization):
    rows, base = fixture.catalog()
    old = rows[0]
    other = {**old, "id": "other-policy"}
    bulletin, payload = fixture.extension_inputs(rows)
    successor = {**bulletin, "id": old["id"], "version": 2, "edition": "fixture-2",
                 "supersedes": record_key(old), "change_reason": "The bulletin replaces the first edition."}
    base = {**base, "records": pin_records([old, other]), "split_groups": [], "judgments": []}
    ledger = ContractSession([old, other, successor, base], record_key(base), fixture.GRANTS,
                             originals=fixture.FIXTURE, clock=lambda: fixture.TIME)
    ledger.configure(fixture.ADMIN, "production")

    def admit(identity, category, source, target):
        proposal = {**payload, "category": category, "inputs": [record_key(source)],
                    "targets": [record_key(target)], "typology": []}
        key = ledger.submit(fixture.EXPERT, identity, proposal)
        return ledger.qualify(fixture.ADMIN, key, "admitted", "Cleared synthetic edition.")

    if authorization == "separate_contributions":
        # Both pins are in the request, but neither contribution pairs the successor with its predecessor.
        proposals = [admit("edition", "revised_source", successor, other),
                     admit("other", "revised_source", other, old)]
    else:
        category = "revised_source" if authorization == "paired" else "new_source"
        proposals = [admit("edition", category, successor, old)]
    args = options(fixture, proposals[0], inputs=list(pin_records([old, other, successor])),
                   operations=[DISCOVER, VERIFY], outputs={"new-clause": "passage"})
    request = ledger.authorize(fixture.ADMIN, "edition-request", **{**args, "contributions": proposals})
    ledger.execution(fixture.ADMIN, request, "running")
    passage = {**rows[1], "id": "new-clause", "source": record_key(successor),
               "locator": {"element_id": "fragile", "start": 0, "end": 40},
               "excerpt": "Fragile parcels also require inspection."}
    result = fixture.draft_delta(ledger, request, [passage])
    assert ledger.receive(fixture.ADMIN, result, [passage]) == "pending_review"
    selected = [successor, passage, other]
    reviews = [ledger.review(fixture.EXPERT, "check-" + row["id"], target=record_key(row),
                             decision="accepted", reason="Verified fixture version.") for row in selected]
    old_review = ledger.review(fixture.EXPERT, "old-edition-check", target=record_key(old),
                              decision="accepted", reason="Checked historical edition.")
    release = {**base, "id": "edition-release", "base": record_key(base), "inputs": pin_records([result]),
               "records": pin_records(selected), "supersessions": [record_key(old)], "reviews": reviews,
               "authorized_by": "1"}

    def preflight(**overrides):
        return ledger.validate_release(fixture.ADMIN, request, {**release, **overrides})

    if authorization != "paired":
        with pytest.raises(ValueError, match="unapproved removal of base records"):
            preflight()
    else:
        assert preflight() == stable_hash(release)
        with pytest.raises(ValueError, match="inventory replaced"):
            preflight(supersessions=[])
        with pytest.raises(ValueError, match="unapproved removal"):
            preflight(records=pin_records([successor, passage]), supersessions=list(base["records"]))
        with pytest.raises(ValueError, match="conflicting active versions"):
            preflight(records=pin_records([*selected, old]), supersessions=[])
        with pytest.raises(ValueError, match="current dependencies"):
            preflight(records=pin_records([old, passage, other]), supersessions=[], reviews=[*reviews, old_review])
        with pytest.raises(ValueError, match="version-bound review"):
            preflight(reviews=reviews[1:])
    assert ledger.get(record_key(base)) == base
    with pytest.raises(KeyError):
        ledger.get(record_key(release))
