"""Replay the fictional parcel contracts in a new output directory."""
import argparse
from copy import deepcopy
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from knowledge_foundry.reasoning_foundry.contracts import SCHEMA, pin_records, record_key, solver_input, validate_records
from knowledge_foundry.reasoning_foundry.extensions import ContractSession, DISCOVER, SCENARIOS, envelope
from knowledge_foundry.reasoning_foundry.sources import resolve_passage
from knowledge_foundry.reasoning_foundry.verification import Verifier, verify
from knowledge_foundry.shared.hashing import file_hash, stable_hash

TIME = "2026-11-29T09:00:00Z"
SCOPE = {"jurisdiction": "fictional", "authority": "parcel desk", "topics": ["parcel inspection"]}
ADMIN = {"id": 1, "admin": True}
EXPERT = {"id": 2, "admin": False}
GRANTS = {"1": ["admission", "authorize", "operator", "release"], "2": ["expert"]}
DIMS = ["family", "topic", "category", "problem"]


def catalog(media="html"):
    source, passage, scenario = json.loads((FIXTURE / "records.json").read_bytes())
    if media == "pdf":
        source.update(media_type="application/pdf", path="parcel-policy.pdf",
                      sha256="fec871849cbaf90d20c36b4494ce4886a1b00a4409a9ebd60e3d83e2c04b0af0")
        passage["locator"].pop("element_id")
        passage["locator"]["page"] = 1
    excerpt = resolve_passage(FIXTURE, source, passage)

    def make(kind, identity, **fields):
        row = envelope(kind, identity, "parcel fixture mapping v2", source["rights"], **fields)
        row["origin"]["kind"] = "fixture"
        return row

    registry = [make("typology", f"parcel-{d}", dimension=d, label=label, definition=label,
                     scope="fictional desk", parents=[], related=[], aliases=[], review_state="candidate")
                for d, label in zip(DIMS, ["Parcels", "Intake", "Source lookup", "Inspect a parcel"])]
    vocab = [make("vocabulary", identity, declaration=kind, meaning=meaning,
                  arguments=[] if kind == "entity_type" else [{"role": "item", "type": "parcel@1"}],
                  distinctions=[], scope="fictional desk", passages=[record_key(passage)],
                  rationale="Fixture interpretation of the located clause.", review_state="candidate")
             for identity, kind, meaning in [("parcel", "entity_type", "An item at the desk."),
                                            ("sealed", "predicate", "The item has a seal."),
                                            ("inspect", "predicate", "The item requires inspection.")]]
    rule = make("knowledge", "inspection-rule", category="rule", statement=excerpt, subject="desk operator",
                modality="requires", scope="fictional desk", derivation="explicit", passages=[record_key(passage)],
                ambiguities=[], review_state="candidate", vocabulary=list(pin_records(vocab)),
                premises=[{"vocabulary": "sealed@1", "arguments": ["item"]}],
                conclusions=[{"vocabulary": "inspect@1", "arguments": ["item"]}], conditions=[], exceptions=[],
                dependencies=[], quantitative=[], temporal=[], applicability="Fictional sealed parcels only.")
    model = make("model", "parcel-model", vocabulary=list(pin_records(vocab)), knowledge=[record_key(rule)],
                 sources=[record_key(source)], typology=list(pin_records(registry)), schema_versions=["rf-2"],
                 checks=["typed links and closed references"], reviews=[], gaps=["no expert review"],
                 generation_scope=[record_key(rule)], review_state="candidate")
    opportunity = make("opportunity", "parcel-opportunity", question=scenario["input"]["task"],
                       knowledge=[record_key(rule)], complexity=scenario["complexity"], priority="low",
                       verification="Check the cited text", typology=model["typology"], model=record_key(model),
                       sources=model["sources"], operations=["lookup"], feasibility="fixture source available",
                       coverage="one sealed parcel", gaps=["professional applicability unreviewed"])
    public = solver_input(scenario)
    step = {"id": "read", "action": "quote", "facts": [], "depends_on": [], "passages": [record_key(passage)],
            "output": excerpt}
    trajectory = make("trajectory", "parcel-trace", scenario=record_key(scenario), provider="fixture", model="none",
                      effort="not_applicable", steps=[step], final_answer=None, termination="evidence located",
                      manifest_sha256=stable_hash({"provider": "literal lookup", "dossier": public, "step": step}))
    capability = make("capability", "quote-check", operation="exact_excerpt", semantics="literal codepoint equality",
                      applicability="resolved original only", backend="literal", backend_version="1",
                      controls=["changed excerpt rejected in tests"])
    def check_quote(values):
        expected = resolve_passage(FIXTURE, source, passage)
        return values["quote"] == expected, "Compared step output with the pinned original span."

    evaluated = verify(capability["operation"], capability["semantics"], {"quote": step["output"]},
                       {("exact_excerpt", "literal codepoint equality"): Verifier("literal-1", check_quote)})
    judgment = make("judgment", "quote-judgment", trajectory=record_key(trajectory), step_id="read",
                    capability=record_key(capability), dimension="source fidelity", reference=[],
                    passages=[record_key(passage)], controls=capability["controls"], affected_descendants=[], **evaluated)
    rows = [source, passage, *registry, *vocab, rule, model, opportunity, scenario, trajectory, capability, judgment]
    for row in rows:
        row["impact_scope"] = deepcopy(SCOPE)
    # A separate jurisdiction gives a known unaffected control.
    unaffected = {**registry[0], "id": "remote-family", "label": "Remote freight",
                  "impact_scope": {**SCOPE, "jurisdiction": "fictional-remote"}}
    rows.append(unaffected)
    base = make("release", "parcel-base", records=pin_records(rows), inputs={record_key(source): stable_hash(source)},
                base=None, reviews=[], judgments=[record_key(judgment)], rights_decision="engineering fixture only",
                authorized_by="fixture bootstrap", timestamp=TIME, mode="production", use="engineering",
                supersessions=[], split_groups=[scenario["group"]])
    validate_records([*rows, base])
    return rows, base


def extension_inputs(rows):
    source = rows[0]
    bulletin = {**source, "id": "parcel-bulletin", "path": "parcel-bulletin.html", "media_type": "text/html",
                "uri": "urn:rf:fixture:parcel-bulletin", "sha256": file_hash(FIXTURE / "parcel-bulletin.html")}
    payload = dict(category="new_source", requested_change="Include the fictional bulletin.", inputs=[record_key(bulletin)],
                   targets=["inspection-rule@1"], rationale="Additional evidence to inspect.", typology=["parcel-topic@1"],
                   sensitivity="synthetic", rights=source["rights"])
    return bulletin, payload


def draft_delta(session, request, changes):
    row = session.get(request)
    impact = session.impact(ADMIN, request, changes)
    return envelope("result", "bulletin-result", "fixture operator", row["rights"],
                    request=request, request_sha256=stable_hash(row), base=row["base"], base_sha256=row["base_sha256"],
                    changes=pin_records(changes), impact=impact,
                    impact_rationale=session.impact_rationale(ADMIN, request, impact["possible"]), checks=["closed graph and bytes"],
                    limitations=["synthetic"], required_review=row["required_review"], status="pending_review",
                    run={"actor": "fixture operator", "provider": "fixture", "model": "none", "effort": "not_applicable",
                         "timestamp": TIME, "inputs": row["inputs"], "outputs": pin_records(changes), "calls": 0, "cost_usd": 0})


def extension(rows, base):
    bulletin, payload = extension_inputs(rows)
    ledger = ContractSession([*rows, base, bulletin], record_key(base), GRANTS, originals=FIXTURE, clock=lambda: TIME)
    recorded = ledger.submit(EXPERT, "demo-bulletin", payload)
    ledger.configure(ADMIN, "production")
    promoted = ledger.promote(ADMIN, recorded, "proposal-bulletin")
    admitted = ledger.qualify(ADMIN, promoted, "admitted", "Fixture rights and original checked.")
    model = ledger.get("parcel-model@1")
    request = ledger.authorize(ADMIN, "bulletin-request", contributions=[admitted], inputs=[
        record_key(bulletin), *model["sources"], *model["typology"], *model["knowledge"], *model["vocabulary"],
        "inspection-clause@1", record_key(model), "parcel-opportunity@1", "parcel-a.en@1"],
        outputs={"bulletin-clause": "passage", "fragile-intake": "typology", "inspection-rule": "knowledge",
                 "parcel-model": "model", "parcel-opportunity": "opportunity", "parcel-a.en": "scenario"},
        operations=[DISCOVER, SCENARIOS], scope=SCOPE,
        rationale="Record the new evidence and topic. Revise the affected task's source scope; leave its old trace for reassessment.",
        exclusions=["unrelated cases", "trajectory generation"], gaps=["possible downstream impact"],
        budget={"max_calls": 0, "max_cost_usd": 0}, access="listed local fixture records only",
        required_review=[{"purpose": "source fidelity", "role": "expert", "target": "bulletin-clause@1"},
                         {"purpose": "modelling", "role": "independent_reviewer", "target": "parcel-model@2"}])
    authorized = ledger.export_request(ADMIN, request)
    ledger.execution(ADMIN, request, "running")
    rule = ledger.get("inspection-rule@1")
    topic = ledger.get("parcel-topic@1")
    passage = {**rows[1], "id": "bulletin-clause", "source": record_key(bulletin),
               "locator": {"element_id": "fragile", "start": 0, "end": 40}, "excerpt": "Fragile parcels also require inspection."}
    phrase = resolve_passage(FIXTURE, bulletin, passage)
    new_topic = {**topic, "id": "fragile-intake", "label": "Fragile intake", "parents": [record_key(topic)]}
    # Preserve the original rule. The additional condition needs separate modelling and review.
    updated = {**rule, "version": 2, "supersedes": record_key(rule), "change_reason": "Record additional applicability gap.",
               "ambiguities": [phrase], "passages": [*rule["passages"], record_key(passage)]}
    revised_model = {**model, "version": 2, "supersedes": record_key(model), "change_reason": "Add bulletin evidence.",
                     "knowledge": [record_key(updated)], "generation_scope": [record_key(updated)],
                     "sources": [*model["sources"], record_key(bulletin)], "typology": [*model["typology"], record_key(new_topic)]}
    opportunity = ledger.get("parcel-opportunity@1")
    revised_opportunity = {**opportunity, "version": 2, "supersedes": record_key(opportunity),
                           "change_reason": "Rebind the opportunity to the revised evidence scope.",
                           "model": record_key(revised_model), "sources": revised_model["sources"],
                           "knowledge": revised_model["knowledge"], "typology": revised_model["typology"]}
    task = ledger.get("parcel-a.en@1")
    revised_task = {**task, "version": 2, "supersedes": record_key(task), "change_reason": "Expand permitted originals.",
                    "model": record_key(revised_model), "opportunities": [record_key(revised_opportunity)],
                    "typology": revised_model["typology"], "input": {**task["input"], "corpus_version": "parcel-corpus-2",
                                                                    "sources": revised_model["sources"]}}
    changes = [passage, new_topic, updated, revised_model, revised_opportunity, revised_task]
    result = draft_delta(ledger, request, changes)
    assert ledger.receive(ADMIN, result, changes) == "pending_review"
    duplicate = ledger.receive(ADMIN, result, changes)
    return {"request.json": authorized, "result.json": result, "changes.json": changes, "history.json": ledger.history,
            "contributions.json": [ledger.get(k) for k in (recorded, promoted, admitted)],
            "mode.json": ledger.get("mode.1@1"), "inputs.json": [bulletin], "duplicate.json": duplicate}


def replay(output, media):
    output.mkdir(parents=True, exist_ok=False)
    rows, base = catalog(media)
    scenario = next(r for r in rows if r["kind"] == "scenario")
    step = next(r for r in rows if r["kind"] == "trajectory")["steps"][0]
    data = {"lookup-run.json": {"provider": "literal lookup", "dossier": solver_input(scenario), "step": step},
            "records.json": rows, "solver-input.json": solver_input(scenario), "base.json": base,
            "applicability.json": verify("professional_applicability", "unspecified", {}, {}), **extension(rows, base)}
    def write(name, value):
        (output / name).write_text(json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n")
    for name, value in data.items():
        write(name, value)
    package = ROOT / "src/knowledge_foundry"
    inputs = [Path(__file__).resolve(), FIXTURE / "records.json", FIXTURE / rows[0]["path"], FIXTURE / "parcel-bulletin.html",
              SCHEMA, package / "__init__.py", *sorted((package / "reasoning_foundry").glob("*.py")),
              *(package / "shared" / name for name in ("__init__.py", "paths.py", "hashing.py"))]
    write("manifest.json", {"schema": "rf-2", "origin": "deterministic fixture", "provider": "local", "model": None,
                            "external_calls": 0, "api_cost_usd": 0, "use": "engineering and review",
                            "python": platform.python_version(), "packages": {p: version(p) for p in ("jsonschema","lxml","pypdfium2")},
                            "inputs": {str(p.relative_to(ROOT)): file_hash(p) for p in inputs},
                            "outputs": {name: file_hash(output / name) for name in data}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--media", choices=["html", "pdf"], default="html")
    args = parser.parse_args()
    replay(args.output, args.media)
