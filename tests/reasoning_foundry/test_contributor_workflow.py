"""Exercise the actual authenticated HTTP and SQLite boundary, including manual return."""

import base64
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
import importlib.util
import json
import socket
from pathlib import Path
from threading import Thread

import pytest

from knowledge_foundry.applications.contributors.foundry import Foundry
from knowledge_foundry.applications.contributors.http import (
    Accounts,
    Contributions,
    ContributorHandler,
    ThreadingHTTPServer,
)
from knowledge_foundry.reasoning_foundry.contracts import pin_records, record_key
from knowledge_foundry.reasoning_foundry.extensions import (
    DISCOVER,
    ORDER,
    REQUIRED,
    REVIEW,
    SCENARIOS,
    TRAJECTORIES,
    VERIFY,
)
from knowledge_foundry.shared.hashing import stable_hash
from knowledge_foundry.shared.paths import REPOSITORY_ROOT as ROOT
from knowledge_foundry.storage.accounts import connect
from knowledge_foundry.storage.foundry import StoredSession
from test_contributors_auth import PASSWORD, login, request
from test_isolation import DISTRIBUTIONS, PACKAGE, sandbox


@pytest.fixture
def workspace(tmp_path, fixture):
    path = tmp_path / "workspace.sqlite3"
    accounts = Accounts(path)
    for name in ("operator", "reviewer", "peer"):
        accounts.add(name + "@example.org", name, PASSWORD, admin=name == "operator")
    rows, base = fixture.catalog()
    with ThreadingHTTPServer(("127.0.0.1", 0), ContributorHandler) as server:
        server.public_origin = "https://corpus.example.org"
        server.session_cookie_name = "__Host-corpus_session"
        server.accounts, server.contributions = accounts, Contributions(path)
        server.foundry = Foundry(path, rows, base, fixture.FIXTURE, fixture=True)
        with closing(connect(path)) as db, db:
            db.executemany("INSERT INTO rf_grants VALUES(?,?)", [(2, "internal"), (2, "expert")])
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cookies = {name: login(server, name + "@example.org")[0] for name in ("operator", "reviewer", "peer")}

        def call(action="", data=None, *, who="operator", status=None):
            code, _, body = request(
                server, "/api/foundry" + ("/" + action if action else ""), data, cookie=cookies[who]
            )
            assert code == (status or (201 if data is not None else 200)), (action, code, body)
            return body

        try:
            yield call, server, path
        finally:
            server.shutdown()
            thread.join()
            server.foundry.store.close()


def deposit(category, **extra):
    target = {
        "trajectory_correction": "parcel-trace@1",
        "knowledge_correction": "inspection-rule@1",
        "scenario_correction": "parcel-a.en@1",
        "revised_source": "parcel-policy@1",
    }.get(category, "parcel-model@1")
    return {
        "category": category,
        "requested_change": "Examine this fictional version.",
        "rationale": "Fixture only.",
        "targets": [target],
        "inputs": ["parcel-policy@1"] if category in {"new_source", "revised_source"} else [],
        "sensitivity": "synthetic",
        "rights_status": "restricted",
        "rights_basis": "Internal fixture.",
        **extra,
    }


def test_standalone_routes_do_not_cross_the_shared_store(workspace):
    call, server, path = workspace
    cookie, _ = login(server, "operator@example.org")
    server.surface = "foundry"
    server.demonstration = True
    # Store a historical attachment in the same SQLite file as the Foundry receipt.
    historical = Contributions(path).add({"id": 1}, "source", {"filename": "legacy.pdf"}, content=b"legacy")
    receipt = call("submit", deposit("problem", targets=[]))
    assert receipt["status"] == "recorded"
    assert call()["demonstration_only"]
    call("mode", {"mode": "production"}, status=403)
    for route in ("/api/catalog", "/api/contributions", "/api/history", f"/documents/{historical['id']}", "/app.js"):
        assert request(server, route, cookie=cookie)[0] == 404
    assert request(server, "/api/sources", {}, cookie=cookie)[0] == 404
    assert request(server, "/api/foundry/documents/" + str(historical["id"]), cookie=cookie)[0] == 404
    assert b"Reasoning Foundry" in request(server, "/")[2]

    # Switch the test handler to the separately launched Corpus configuration.
    server.surface = "corpus"
    server.catalog, server.cases = {}, {}
    assert b"Corpus LCB-FT" in request(server, "/")[2]
    assert request(server, "/api/catalog", cookie=cookie)[0] == 200
    assert request(server, f"/documents/{historical['id']}", cookie=cookie)[2] == b"legacy"
    assert request(server, f"/documents/{receipt['id']}", cookie=cookie)[0] == 404
    assert request(server, "/api/foundry", cookie=cookie)[0] == 404
    assert request(server, "/api/foundry/submit", {}, cookie=cookie)[0] == 404
    assert request(server, "/foundry.js", cookie=cookie)[0] == 404


def qualify(call, receipt, decision="admitted", **fields):
    return call(
        "qualify",
        {
            **receipt,
            "reason": "Checked fictional scope, rights, relevance and privacy.",
            "decision": decision,
            **fields,
        },
    )


def configuration(call, mode):
    return call("mode", {"mode": mode})


def authorization(base, contributions, inputs, outputs, operations, fixture):
    return dict(
        base=base,
        contributions=contributions,
        inputs=inputs,
        outputs=outputs,
        operations=operations,
        scope=fixture.SCOPE,
        rationale="Only the listed operations address this fictional material.",
        exclusions=["Other scenarios", "External distribution"],
        gaps=["No human assessment"],
        budget={"max_calls": 0, "max_cost_usd": 0},
        access="Mounted allowlist only",
        required_review=["review"],
    )


def test_targetless_proposals_and_pending_rights(workspace, fixture):
    call, _, _ = workspace
    initial = call()
    family = call("submit", deposit("family", targets=[]), who="reviewer")
    assert family["status"] == "recorded"
    for category in ("topic", "category", "problem", "case"):
        assert call("submit", deposit(category, targets=[]))["status"] == "recorded"

    pending = deposit("family", targets=[], rights_status="unresolved")
    del pending["rights_basis"]
    pending_receipt = call("submit", pending, who="reviewer")
    assert pending_receipt["status"] == "recorded"
    metadata = next(r["metadata"] for r in call()["receipts"] if r["id"] == pending_receipt["id"])
    assert metadata["targets"] == []
    assert metadata["rights"]["status"] == "unresolved"
    assert metadata["rights"]["basis"] == "Non renseigné au dépôt."

    call("submit", deposit("family", targets=[], rights_basis=""), status=400)
    for category in (
        "knowledge_correction", "scenario_correction", "trajectory_correction",
        "positive_review", "negative_review", "no_action", "revised_source",
    ):
        call("submit", deposit(category, targets=[]), status=400)

    configuration(call, "production")
    call("promote", {**pending_receipt, "reason": "Rights are not established."}, status=403)
    pending_production = call("submit", pending, who="reviewer")
    assert pending_production["status"] == "submitted"
    qualify(call, pending_production, "needs_clarification")
    latest = next(r for r in call()["receipts"] if r["id"] == pending_production["id"])
    call(
        "qualify",
        {"id": latest["id"], "version": latest["version"], "decision": "admitted", "reason": "Rights still pending."},
        status=403,
    )

    proposal = call("promote", {**family, "reason": "Examine the proposed family."})
    admitted = qualify(call, proposal)
    assert admitted["inputs"] == []
    plan = authorization(
        initial["base"], [admitted["admission"]], ["parcel-model@1"],
        {"new-parcel-family": "typology"}, [DISCOVER], fixture,
    )
    key = call("authorize", plan)["request"]
    authorized = call("export", {"request": key})
    assert authorized["targets"] == [] and list(authorized["inputs"]) == ["parcel-model@1"]
    assert call()["base_sha256"] == initial["base_sha256"]


def test_history_modes_ownership_and_routing(workspace, fixture, monkeypatch):
    call, server, path = workspace
    initial = call()
    call(who="peer", status=403)
    assert initial["mode"] == "demonstration" and initial["events"] == []
    dispatches = []
    connections = []
    connect_socket = socket.socket.connect

    def local_connection(sock, address):
        if address[0] != "127.0.0.1":
            connections.append(address)
            raise AssertionError("Unexpected external connection")
        return connect_socket(sock, address)

    def unexpected_dispatch(*args, **kwargs):
        dispatches.append(True)
        raise AssertionError("Unexpected downstream action")

    with monkeypatch.context() as hooks:
        hooks.setattr(socket.socket, "connect", local_connection)
        for name in ("admit", "authorize", "execution", "impact", "receive", "review", "release"):
            hooks.setattr(StoredSession, name, unexpected_dispatch)
        for kind in REQUIRED:
            call("submit", deposit(kind), who="reviewer")
    assert dispatches == connections == []
    call("submit", deposit("topic", mode="production"), status=400)
    restricted = call("submit", deposit("topic", sensitivity="restricted"), who="reviewer")
    call("submit", deposit("category", typology=["missing@1"]), status=400)
    call(
        "submit",
        deposit(
            "new_source",
            source={
                "mode": "url",
                "title": "URL",
                "issuer": "desk",
                "language": "en",
                "version": "one",
                "url": "file:///unavailable",
            },
        ),
        status=400,
    )
    history = call()
    assert len(history["receipts"]) == len(REQUIRED) + 1
    assert {r["status"] for r in history["receipts"]} == {"recorded"}
    assert all(r["actor"] == "reviewer" and r["occurred_at"] for r in history["receipts"])
    assert history["events"] == history["queue"] == history["releases"] == []
    assert initial["base_sha256"] == history["base_sha256"]
    with closing(connect(path)) as db:
        assert db.execute("SELECT count(*) FROM rf_records").fetchone()[0] == 0
    for action in ("authorize", "export", "receive", "impact", "release", "review", "execution", "bundle"):
        call(action, {}, status=403)
    call("mode", {"mode": "production"}, who="reviewer", status=403)
    configuration(call, "production")
    assert len(call()["receipts"]) == len(history["receipts"]) and not call()["queue"]
    call("promote", {**restricted, "reason": "Still restricted"}, status=403)
    original = next(
        r for r in history["receipts"] if r["metadata"]["category"] == "topic" and r["id"] != restricted["id"]
    )
    fields = {"id": original["id"], "version": 1, "reason": "Refresh scope and rights."}
    call("promote", fields, who="reviewer", status=403)
    promoted = call("promote", fields)
    call("promote", fields, status=400)
    assert call()["receipts"][0]["metadata"]["promotion_of"] == {"id": original["id"], "version": 1}
    call("qualify", {**promoted, "decision": "admitted", "reason": "Role check"}, who="reviewer", status=403)
    other = call("submit", deposit("topic"))
    call("withdraw", {**other, "reason": "Other user"}, who="reviewer", status=403)
    call("withdraw", {**other, "reason": "Owner withdrawal"})
    assert other["id"] not in {r["id"] for r in call(who="reviewer")["receipts"]}
    for category in (
        "family",
        "problem",
        "trajectory_correction",
        "positive_review",
        "negative_review",
        "no_action",
    ):
        receipt = call("submit", deposit(category), who="reviewer")
        if category == "no_action":
            assert qualify(call, receipt, "no_action")["status"] == "no_action"
            continue
        admission = qualify(call, receipt)["admission"]
        target = deposit(category)["targets"][0]
        plan = authorization(initial["base"], [admission], [target], {}, REQUIRED[category], fixture)
        call("authorize", plan | {"operations": []}, status=400)
        if category == "trajectory_correction":
            call("authorize", plan | {"operations": [DISCOVER, VERIFY]}, status=400)
        key = call("authorize", plan)["request"]
        request_row = call("export", {"request": key})
        assert request_row["operations"] == REQUIRED[category]
        assert request_row["no_generation"] == (category in {"positive_review", "negative_review"})
        if category == "positive_review":
            call("execution", {"request": key, "state": "running"})
            impact = call("impact", {"request": key, "changes": []})
            module = worker_module()
            result = module.result({"request": request_row}, [], impact, fixture.TIME)
            call("receive", {"request": key, "changes": [], "result": result})
            call(
                "review",
                {
                    "request": key,
                    "target": target,
                    "role": "expert",
                    "decision": "accepted",
                    "reason": "Synthetic review-only exercise.",
                },
                who="reviewer",
            )
        if category == "negative_review":
            call(
                "withdraw",
                {"id": receipt["id"], "version": 2, "reason": "Retracted by submitter."},
                who="reviewer",
            )
            call("export", {"request": key}, status=400)
    assert not call()["releases"]


def worker_module():
    path = ROOT / "examples/reasoning-foundry/manual_fixture.py"
    spec = importlib.util.spec_from_file_location("manual_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def manual_run(bundle, directory):
    directory.mkdir()
    bundle_path = directory / "authorized.json"
    bundle_path.write_text(json.dumps(bundle))
    output = directory / "worker"
    output.mkdir()
    files = [
        Path("examples/reasoning-foundry/manual_fixture.py"),
        Path("schemas/reasoning-foundry-v2.json"),
        PACKAGE / "__init__.py",
        *(PACKAGE / "shared" / p for p in ("__init__.py", "paths.py", "hashing.py")),
        *(
            PACKAGE / "reasoning_foundry" / p
            for p in ("__init__.py", "contracts.py", "extensions.py", "sources.py")
        ),
    ]
    mounts = {ROOT / p: p for p in files}
    mounts[bundle_path] = "authorized.json"
    canary = directory / "private-canary"
    canary.write_text("withheld")
    report = sandbox(
        mounts,
        output,
        """
sys.argv=['manual_fixture.py','authorized.json','/out/changes.json']
runpy.run_path('examples/reasoning-foundry/manual_fixture.py',run_name='__main__')
""",
        [
            str(canary),
            str(ROOT / "artifacts/contributions/contributions.sqlite3"),
            str(ROOT / "artifacts/reasoning-foundry/20261129-verification-001/jugements.json"),
        ],
        packages=DISTRIBUTIONS,
    )
    (directory / "isolation.json").write_text(json.dumps(report))
    return json.loads((output / "changes.json").read_bytes())["changes"]


def test_manual_round_trip_and_recovery(workspace, tmp_path, fixture):
    call, server, path = workspace
    initial = call()
    source = {
        "mode": "file",
        "filename": "bulletin.html",
        "title": "Fictional bulletin",
        "issuer": "Parcel desk",
        "version": "fixture-2",
        "language": "en",
        "content": base64.b64encode((fixture.FIXTURE / "parcel-bulletin.html").read_bytes()).decode(),
    }
    # Persist an actual attachment in Demonstration, then explicitly transfer one receipt.
    demo = call("submit", deposit("new_source", source=source, inputs=[], targets=[]), who="reviewer")
    configuration(call, "production")
    proposal = call("promote", {**demo, "reason": "Select this bulletin for qualification."})
    admitted = qualify(call, proposal, authority="Fictional desk", jurisdiction="fictional")
    problem = qualify(call, call("submit", deposit("problem"), who="reviewer"))
    base = initial["base"]
    base_row = call("records/" + base)["record"]
    inputs = [
        k
        for k in base_row["records"]
        if k not in {"remote-family@1", "parcel-trace@1", "quote-judgment@1", "quote-check@1"}
    ]
    outputs = {
        "fragile-clause": "passage",
        "fragile": "vocabulary",
        "fragile-rule": "knowledge",
        "fragile-model": "model",
        "fragile-opportunity": "opportunity",
        "fragile-b.en": "scenario",
        **{"fragile-" + dim: "typology" for dim in fixture.DIMS},
    }
    plan = authorization(
        base,
        [admitted["admission"], problem["admission"]],
        inputs + admitted["inputs"],
        outputs,
        [DISCOVER, SCENARIOS],
        fixture,
    )
    request_key = call("authorize", plan)["request"]
    stale = call("authorize", plan)["request"]
    call("export", {"request": request_key}, who="reviewer", status=403)
    for index in (0, 1):
        if index:
            correction = qualify(call, call("submit", deposit("trajectory_correction"), who="reviewer"))
            plan = authorization(
                call()["base"],
                [correction["admission"]],
                [
                    "parcel-trace@1",
                    "quote-judgment@1",
                    "quote-check@1",
                    "parcel-a.en@1",
                    "inspection-clause@1",
                    "parcel-policy@1",
                ],
                {"parcel-trace": "trajectory", "quote-judgment": "judgment"},
                [TRAJECTORIES, VERIFY],
                fixture,
            )
            request_key = call("authorize", plan)["request"]
        key = {"request": request_key}
        bundle = call("bundle", key)
        assert pin_records(bundle["inputs"]) == bundle["request"]["inputs"]
        configuration(call, "demonstration")
        for action in ("export", "receive", "review", "release"):
            call(action, key, status=403)
        configuration(call, "production")
        call("export", key, status=400)
        call("recheck", key)
        call("execution", key | {"state": "running"})
        directory = tmp_path / f"manual-{index}"
        changes = manual_run(bundle, directory)
        impact = call("impact", key | {"changes": changes})
        assert "remote-family@1" in impact["impact"]["unchanged"]
        if index:
            assert set(impact["impact"]["direct"]) == {"parcel-trace@1", "quote-judgment@1"}
            assert not impact["impact"]["possible"]
        else:
            assert impact["impact"]["possible"] and impact["impact"]["transitive"]
        result = worker_module().result(bundle, changes, impact, fixture.TIME)
        returned = key | {"changes": changes, "result": result}
        invalid = deepcopy(returned)
        invalid["result"]["base_sha256"] = "0" * 64
        call("receive", invalid, status=400)
        invalid = deepcopy(returned)
        invalid["changes"][0]["origin"]["actor"] = "Different hash"
        call("receive", invalid, status=400)
        call("receive", returned, who="reviewer", status=403)
        with ThreadPoolExecutor(max_workers=2) as workers:
            received = list(workers.map(lambda _: call("receive", returned)["status"], range(2)))
        assert sorted(received) == ["already_received", "pending_review"]
        assert call("receive", returned)["status"] == "already_received"
        if index:
            for version in (1, 2):
                trace_pin = f"parcel-trace@{version}"
                detail = call("records/" + trace_pin, who="reviewer")
                assert record_key(detail["trajectory"]) == trace_pin
                judgment, = detail["findings"]
                assert record_key(judgment) == f"quote-judgment@{version}"
                assert judgment["trajectory"] == trace_pin
        call("release", key | {"reviews": [], "reason": "Missing reviews."}, status=400)
        selected = set(result["changes"]) | set().union(
            *(impact["impact"][k] for k in ("direct", "transitive", "possible"))
        )
        selected -= set(r["supersedes"] for r in changes if "supersedes" in r)
        if not index:
            selected.update(admitted["inputs"])
        decisions = []
        for pin in sorted(selected):
            review = key | {
                "target": pin,
                "role": "expert",
                "decision": "accepted",
                "reason": "Fixture-only internal review.",
            }
            if not decisions:
                prior = call("review", review | {"decision": "revise"}, who="reviewer")["review"]
                review["previous"] = prior
            decisions.append(call("review", review, who="reviewer")["review"])
        release = key | {"reviews": decisions, "reason": "Fictional engineering version only."}
        call("release", release, who="reviewer", status=403)
        call("release", release | {"use": "training"}, status=400)
        if not index:
            dispute = call("submit", deposit("negative_review"), who="reviewer")
            hold = qualify(call, dispute)
            call("release", release, status=400)
            call("withdraw", hold | {"reason": "Fictional dispute retracted."}, who="reviewer")
        accepted = call("release", release)
        released = call("records/" + accepted["release"])["record"]
        assert released["records"]["remote-family@1"] == base_row["records"]["remote-family@1"]
        assert result["changes"].items() <= released["records"].items()
        assert call("records/" + base)["record"] == base_row
        (directory / "returned.json").write_text(json.dumps(returned, indent=2))
        (directory / "release.json").write_text(json.dumps(released, indent=2))
    call("export", {"request": stale}, status=400)
    call("recheck", {"request": stale}, status=400)
    before = call()
    server.foundry.store.close()
    rows, genesis = fixture.catalog()
    server.foundry = Foundry(path, rows, genesis, fixture.FIXTURE, fixture=True)
    assert call() == before
    assert len(before["releases"]) == 2 and {r["kind"] for r in before["records"]} >= {"scenario", "typology"}
    (tmp_path / "final-state.json").write_text(json.dumps(before, indent=2))


def test_reference_capture_and_attachment_access(workspace, fixture):
    call, server, path = workspace
    source = dict(
        mode="url",
        url="https://example.invalid/bulletin",
        title="Fictional reference",
        issuer="Desk",
        language="en",
        version="two",
    )
    note = call("submit", deposit("new_source", source=source, inputs=[], targets=[]), who="reviewer")
    configuration(call, "production")
    proposal = call("promote", note | {"reason": "Qualify the specific edition."})
    args = proposal | {
        "decision": "admitted",
        "reason": "Checked metadata",
        "authority": "desk",
        "jurisdiction": "fictional",
    }
    call("qualify", args, status=400)
    content = (fixture.FIXTURE / "parcel-bulletin.html").read_bytes()
    file = dict(source, mode="file", filename="bulletin.html", content=base64.b64encode(content).decode())
    call("qualify", args | {"capture": file | {"version": "different"}}, status=400)
    admission = call("qualify", args | {"capture": file})
    assert call("records/" + admission["inputs"][0])["record"]["uri"] == source["url"]
    upload = call("submit", deposit("new_source", source=file, inputs=[], targets=[]))
    assert call("documents/" + str(upload["id"])) == content
    call("documents/" + str(upload["id"]), who="reviewer", status=404)
    call("submit", deposit("new_source", source=file | {"filename": "broken.pdf"}), status=400)
    unresolved = call("submit", deposit("problem", rights_status="unresolved"))
    call("qualify", unresolved | {"decision": "admitted", "reason": "Missing rights"}, status=403)
    assert qualify(call, unresolved, "needs_clarification")["status"] == "needs_clarification"


def test_documentary_inventory_and_reservations(tmp_path):
    from knowledge_foundry.applications.contributors.foundry_catalog import CANDIDATE, read_catalog
    from knowledge_foundry.reasoning_foundry.contracts import dependencies

    if not (ROOT / "artifacts/reasoning-foundry" / CANDIDATE / "manifest.json").exists():
        pytest.skip("Pinned internal review artifacts unavailable")
    rows, base, dispositions, observations = read_catalog()
    index = {record_key(r): r for r in rows}
    assert len(dispositions) == 21 and sum(d["affectation"] == "evaluation" for d in dispositions) == 14
    assert all(
        d["expert_humain"] == "pending" and d["allowed_uses"] == ["engineering", "review"]
        for d in dispositions
    )
    assert sum(len(d["jugements"]) for d in dispositions) == 691
    assert sum(len(index[d["trajectoire"]]["steps"]) for d in dispositions) == 109
    assert all(observations[d["trajectoire"]] for d in dispositions)
    assert all(
        dep in base["records"]
        for k in base["records"]
        for dep, _ in dependencies(index[k])
        if dep != index[k].get("supersedes")
    )
    path = tmp_path / "review.sqlite"
    accounts = Accounts(path)
    accounts.add("owner@example.invalid", "Test", PASSWORD, admin=True)
    Contributions(path)
    app = Foundry(path, rows, base, ROOT, dispositions, observations)
    owner = {"id": 1, "admin": True}
    try:
        app.change(owner, "mode", {"mode": "production"})
        pin = next(d["scenario"] for d in dispositions if d["affectation"] == "evaluation")
        with pytest.raises(PermissionError):
            app.change(
                owner,
                "authorize",
                {
                    "base": record_key(base),
                    "budget": {"max_calls": 0, "max_cost_usd": 0},
                    "operations": [SCENARIOS],
                    "required_review": ["review"],
                    "inputs": [pin],
                    "outputs": {},
                },
            )
    finally:
        app.store.close()


def test_documentary_generation_scope_and_correction(tmp_path, fixture, monkeypatch):
    from knowledge_foundry.applications.contributors.foundry_catalog import CANDIDATE, read_catalog
    from knowledge_foundry.reasoning_foundry.extensions import ContractSession

    if not (ROOT / "artifacts/reasoning-foundry" / CANDIDATE / "manifest.json").exists():
        pytest.skip("Pinned internal review artifacts unavailable")
    path = tmp_path / "scope.sqlite"
    Accounts(path).add("scope@example.invalid", "Test", PASSWORD, admin=True)
    Contributions(path)
    rows, base, dispositions, observations = read_catalog()
    app = Foundry(path, rows, base, ROOT, dispositions, observations)
    owner = {"id": 1, "admin": True}
    model, excluded, allowed = "mod-vigilance-fr@2", "k-extrait@1", "k-identite@1"

    def call(action, data):
        return app.change(owner, action, data)

    def plan(category, target, inputs, operations, outputs):
        receipt = call("submit", deposit(category, targets=[target], inputs=inputs))
        admitted = qualify(call, receipt)
        return authorization(record_key(base), [admitted["admission"]], [target, *inputs],
                             outputs, operations, fixture)

    try:
        configuration(call, "production")
        generation = plan("problem", model, [], [SCENARIOS], {"controle": "scenario"})
        denied = generation | {"inputs": [model, excluded]}
        with pytest.raises(ValueError, match=excluded):
            call("authorize", denied)
        with pytest.raises(ValueError, match=excluded):
            call("authorize", denied | {"operations": [DISCOVER, SCENARIOS]})

        # Seed an authorization as persisted by the predecessor, then reopen it through the service.
        with monkeypatch.context() as legacy:
            legacy.setattr(StoredSession, "authorize", ContractSession.authorize)
            old = call("authorize", denied)
        for action, data in (("export", old), ("bundle", old), ("recheck", old),
                             ("execution", old | {"state": "running"})):
            with pytest.raises(ValueError, match=excluded):
                call(action, data)
        correction = plan("knowledge_correction", excluded, ["revue-k-extrait@1"],
                          [DISCOVER, VERIFY], {"k-extrait": "knowledge"})
        bundle = call("bundle", call("authorize", correction))
        assert set(bundle["request"]["inputs"]) == {excluded, "revue-k-extrait@1"}
        assert app.record(owner, excluded)["record"]["id"] == "k-extrait"
        assert app.record(owner, "revue-k-extrait@1")["record"]["decision"] == "revise"
        with pytest.raises(ValueError, match=excluded):
            call("authorize", correction | {"operations": [DISCOVER, SCENARIOS, VERIFY]})
        valid = call("bundle", call("authorize", generation | {"inputs": [model, allowed]}))
        assert set(valid["request"]["inputs"]) == {model, allowed}
        assert app.summary(owner)["base_sha256"] == stable_hash(base)
        assert not app.summary(owner)["releases"]
    finally:
        app.store.close()


def test_rule_correction_holds_stale_descendants(workspace, fixture):
    call, _, _ = workspace
    configuration(call, "production")
    base = call()["base"]
    original = call("records/" + base)["record"]
    proposal = call("submit", deposit("knowledge_correction"), who="reviewer")
    admitted = qualify(call, proposal)
    pin = "inspection-rule@1"
    inputs = [pin, "parcel-policy@1", "inspection-clause@1", "parcel@1", "sealed@1", "inspect@1"]
    plan = authorization(
        base, [admitted["admission"]], inputs, {"inspection-rule": "knowledge"}, [DISCOVER, VERIFY], fixture
    )
    key = call("authorize", plan)
    bundle = call("bundle", key)
    call("execution", key | {"state": "running"})
    rule = next(row for row in bundle["inputs"] if record_key(row) == pin)
    changes = [
        rule
        | {
            "version": 2,
            "supersedes": pin,
            "change_reason": "Limit the interpretation to the sealed-item clause.",
            "applicability": "Sealed parcels at the fictional desk only.",
            "impact_scope": fixture.SCOPE,
        }
    ]
    impact = call("impact", key | {"changes": changes})
    assert {pin, "parcel-model@1"} <= set(impact["impact"]["direct"])
    assert {"parcel-a.en@1", "parcel-trace@1", "quote-judgment@1"} <= set(impact["impact"]["transitive"])
    assert impact["impact"]["possible"] and impact["impact"]["unchanged"] == ["remote-family@1"]
    result = worker_module().result(bundle, changes, impact, fixture.TIME)
    call("receive", key | {"result": result, "changes": changes})
    targets = set(original["records"]) - {pin, "remote-family@1"} | {"inspection-rule@2"}
    decisions = [
        call(
            "review",
            key
            | {
                "target": target,
                "decision": "accepted",
                "role": "expert",
                "reason": "Simulated review of this exact version.",
            },
            who="reviewer",
        )["review"]
        for target in sorted(targets)
    ]
    failure = call(
        "release", key | {"reviews": decisions, "reason": "Attempt with old model dependency."}, status=400
    )
    assert "current dependencies" in failure["error"]
    assert call()["base"] == base and call("records/" + base)["record"] == original


def test_catalog_candidates_and_native_xml_admission(workspace):
    from knowledge_foundry.applications.contributors.foundry_catalog import read_typology_candidates

    call, server, _ = workspace
    server.foundry.typology_candidates = read_typology_candidates()
    summary = call(who="reviewer")
    family = next(row for row in summary["typology_candidates"] if row["dimension"] == "family")
    assert family["label"] == "Droit fiscal"
    pin = record_key(family)
    assert pin not in {r["pin"] for r in summary["records"]}
    call(who="peer", status=403)
    call("submit", deposit("problem", targets=[], typology=[pin]), status=400)
    configuration(call, "production")
    content = b"<ARTICLE><BODY>Fictional provision</BODY></ARTICLE>"
    source = dict(mode="file", title="Fixture", issuer="Desk", version="one", language="en",
                  filename="edition.xml", content=base64.b64encode(content).decode())
    submission = deposit("new_source", source=source, targets=[], inputs=[])
    bad_source = dict(source, content=base64.b64encode(b"<ARTICLE").decode())
    call("submit", submission | {"source": bad_source}, status=400)
    receipt = call("submit", submission)
    result = qualify(call, receipt, authority="Fictional desk", jurisdiction="fictional")
    assert call("records/" + result["inputs"][0])["record"]["media_type"] == "application/xml"
    assert call("documents/" + str(receipt["id"])) == content
    assert call()["base_sha256"] == summary["base_sha256"]
