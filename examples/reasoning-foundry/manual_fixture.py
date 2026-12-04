"""Deterministic manual worker for the fictional parcel bulletin and quote correction."""

import argparse
import base64
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from knowledge_foundry.reasoning_foundry.contracts import pin_records, record_key, validate_record
from knowledge_foundry.reasoning_foundry.extensions import DISCOVER, SCENARIOS, TRAJECTORIES, VERIFY, envelope
from knowledge_foundry.shared.hashing import stable_hash
from lxml import html


def generate(bundle):
    request = bundle["request"]
    validate_record(request, "request")
    inputs = bundle["inputs"]
    if (
        request["mode"] != "production"
        or request["state"] != "authorized"
        or request["scope"]["jurisdiction"] != "fictional"
        or pin_records(inputs) != request["inputs"]
        or request["budget"] != {"max_calls": 0, "max_cost_usd": 0}
    ):
        raise ValueError("Invalid fictional request")
    rows = {record_key(row): row for row in inputs}
    for key, encoded in bundle["originals"].items():
        if sha256(base64.b64decode(encoded, validate=True)).hexdigest() != rows[key]["sha256"]:
            raise ValueError("Changed original")
    origin = {"kind": "fixture", "actor": "local parcel fixture"}

    def derive(template, identity, **fields):
        return {
            **deepcopy(rows[template]),
            "id": identity,
            "origin": origin,
            "impact_scope": request["scope"],
            **fields,
        }

    if request["operations"] == [TRAJECTORIES, VERIFY]:
        trace = rows["parcel-trace@1"]
        step = {**trace["steps"][0], "action": "Read the exact source clause before comparing the quote."}
        trace2 = derive(
            "parcel-trace@1",
            "parcel-trace",
            version=2,
            supersedes="parcel-trace@1",
            steps=[step],
            change_reason="Clarify the source lookup action.",
            manifest_sha256=stable_hash([request["inputs"], step]),
        )
        clause = rows["inspection-clause@1"]
        original = base64.b64decode(bundle["originals"][clause["source"]])
        matches = html.fromstring(original).xpath("//*[@id=$id]", id=clause["locator"]["element_id"])
        if len(matches) != 1 or step["output"] != matches[0].text_content():
            raise ValueError("Quote correction failed exact source check")
        judgment = derive(
            "quote-judgment@1",
            "quote-judgment",
            version=2,
            supersedes="quote-judgment@1",
            trajectory=record_key(trace2),
            change_reason="Rechecked the revised quote step.",
        )
        changes = [trace2, judgment]
    elif request["operations"] == [DISCOVER, SCENARIOS]:
        (bulletin,) = [r for r in rows.values() if r["kind"] == "source" and r["path"].startswith("uploads/")]
        original = base64.b64decode(bundle["originals"][record_key(bulletin)])
        (element,) = html.fromstring(original).xpath("//*[@id='fragile']")
        excerpt = element.text_content()
        if excerpt != "Fragile parcels also require inspection.":
            raise ValueError("Unrecognized fictional edition")
        clause = derive(
            "inspection-clause@1",
            "fragile-clause",
            source=record_key(bulletin),
            excerpt=excerpt,
            locator={"element_id": "fragile", "start": 0, "end": len(excerpt)},
        )
        labels = {
            "family": "Fragile goods",
            "topic": "Fragility at intake",
            "category": "Bulletin lookup",
            "problem": "Inspect a fragile parcel",
        }
        registry = [
            derive(
                f"parcel-{dim}@1",
                f"fragile-{dim}",
                label=label,
                definition=label,
                parents=[f"parcel-{dim}@1"],
                related=["parcel-topic@1"] if dim == "problem" else [],
            )
            for dim, label in labels.items()
        ]
        fragile = derive("sealed@1", "fragile", meaning="The item is fragile.", passages=[record_key(clause)])
        rule = derive(
            "inspection-rule@1",
            "fragile-rule",
            statement=excerpt,
            passages=[record_key(clause)],
            vocabulary=["parcel@1", record_key(fragile), "inspect@1"],
            premises=[{"vocabulary": record_key(fragile), "arguments": ["item"]}],
            applicability="Fictional fragile parcels only.",
        )
        links = list(pin_records(registry)) + ["parcel-family@1"]
        model = derive(
            "parcel-model@1",
            "fragile-model",
            vocabulary=rule["vocabulary"],
            knowledge=[record_key(rule)],
            generation_scope=[record_key(rule)],
            sources=[record_key(bulletin)],
            typology=links,
        )
        task = "Does fragile parcel B require inspection under this bulletin?"
        opportunity = derive(
            "parcel-opportunity@1",
            "fragile-opportunity",
            question=task,
            model=record_key(model),
            knowledge=model["knowledge"],
            sources=model["sources"],
            typology=links,
        )
        dossier = derive(
            "parcel-a.en@1",
            "fragile-b.en",
            model=record_key(model),
            group="fragile-intake",
            typology=links,
            opportunities=[record_key(opportunity)],
            input={
                **rows["parcel-a.en@1"]["input"],
                "case_id": "fragile-b",
                "corpus_version": "fragile-fixture-1",
                "sources": model["sources"],
                "facts": [{"id": "fragile-b", "text": "Parcel B is fragile.", "origin": "synthetic"}],
                "task": task,
            },
        )
        changes = [clause, *registry, fragile, rule, model, opportunity, dossier]
    else:
        raise ValueError("Operations outside fixture")
    if {r["id"]: r["kind"] for r in changes} != request["output_kinds"]:
        raise ValueError("Outputs outside scope")
    for r in changes:
        validate_record(r)
    return changes


def result(bundle, changes, impact, timestamp):
    request = bundle["request"]
    return envelope(
        "result",
        "result-" + request["id"],
        "manual fixture",
        request["rights"],
        request=record_key(request),
        request_sha256=stable_hash(request),
        base=request["base"],
        base_sha256=request["base_sha256"],
        changes=pin_records(changes),
        **impact,
        checks=["allowlist digests", "exact fixture original", "versioned outputs"],
        limitations=["Fictional engineering fixture; human expertise pending."],
        required_review=request["required_review"],
        status="pending_review",
        run={
            "actor": "manual fixture",
            "provider": "fixture",
            "model": "none",
            "effort": "not_applicable",
            "timestamp": timestamp,
            "inputs": request["inputs"],
            "outputs": pin_records(changes),
            "calls": 0,
            "cost_usd": 0,
        },
    )


if __name__ == "__main__":
    from datetime import datetime, timezone

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--impact", type=Path)
    args = parser.parse_args()
    bundle = json.loads(args.bundle.read_bytes())
    changes = generate(bundle)
    output = {"changes": changes}
    if args.impact:
        output["result"] = result(
            bundle, changes, json.loads(args.impact.read_bytes()), datetime.now(timezone.utc).isoformat()
        )
    with args.output.open("x") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
