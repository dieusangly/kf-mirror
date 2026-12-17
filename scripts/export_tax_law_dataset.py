"""Export qualified Tax Law splits for Qwen or reproduce a pinned historical export."""

import argparse
from collections import Counter
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from jinja2.sandbox import SandboxedEnvironment
from tokenizers import Tokenizer

from knowledge_foundry.reasoning_foundry.contracts import check_pins, pin_records, record_key
from knowledge_foundry.shared.hashing import file_hash, stable_hash
from knowledge_foundry.shared.paths import REPOSITORY_ROOT


QWEN = "Qwen/Qwen3.5-9B"
QWEN_REVISION = "c202236235762e1c871ad0ccb60c8ee5ba337b9a"
QWEN_FILES = {
    "chat_template.jinja": "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715",
    "tokenizer.json": "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42",
}
TOKEN_LIMIT = 32_768
CHAT_END = 248046


def pinned_bytes(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Unapproved or changed input: {path.name}")
    return data


def project(case, answer, explanation, excerpts, editions):
    dossier = case["input"]
    if dossier["locale"] != "fr-FR" or any(f["origin"] != "synthetic" for f in dossier["facts"]):
        raise ValueError("Expected a synthetic French documentary dossier")
    facts = [f"[{fact['id']}] {fact['text']}" for fact in dossier["facts"]]
    passages = [f"[{pin}] {editions[record['source']]['edition']} — {record['excerpt']}"
                for pin, record in excerpts.items()]
    prompt = [
        dossier["scope"],
        f"Date de référence : {dossier['assessment_date']}",
        "Faits\n" + "\n".join(facts),
        "Extraits de référence\n" + "\n\n".join(passages),
        dossier["task"],
        "Citez les identifiants des faits et des extraits utilisés.",
    ]
    cited = set(answer["passages"])
    cited.update(pin for step in explanation["steps"] for pin in step["passages"])
    if not cited or not cited <= excerpts.keys():
        raise ValueError("Target cites a passage outside the prompt evidence")
    completion = []
    for field, heading in (("decisions", "Conclusion"), ("findings", "Constats"),
                           ("missing_facts", "Éléments manquants"), ("alternatives", "Options")):
        if answer[field]:
            completion.append(heading + "\n" + "\n".join(f"- {item}" for item in answer[field]))
    completion.append("Textes cités : " + " ".join(f"[{pin}]" for pin in answer["passages"]))
    steps = []
    for step in explanation["steps"]:
        refs = " ".join(f"[{pin}]" for pin in (*step["facts"], *step["passages"], *step["depends_on"]))
        steps.append(f"[{step['id']}] {step['action']} — {step['output']} {refs}".rstrip())
    completion.append("Justification\n" + "\n".join(steps))
    return {"prompt": [{"role": "user", "content": "\n\n".join(prompt)}],
            "completion": [{"role": "assistant", "content": "\n\n".join(completion)}]}


def load_qwen(folder):
    template = pinned_bytes(folder / "chat_template.jinja", QWEN_FILES["chat_template.jinja"])
    tokenizer = pinned_bytes(folder / "tokenizer.json", QWEN_FILES["tokenizer.json"])
    return SandboxedEnvironment().from_string(template.decode()), Tokenizer.from_str(tokenizer.decode())


def format_counts(row, template, tokenizer, limit=TOKEN_LIMIT):
    if set(row) != {"prompt", "completion"}:
        raise ValueError("Expected conversational prompt and completion")
    for field, role in (("prompt", "user"), ("completion", "assistant")):
        messages = row[field]
        if (not isinstance(messages, list) or len(messages) != 1 or not isinstance(messages[0], dict)
                or messages[0].keys() != {"role", "content"} or messages[0]["role"] != role
                or not isinstance(messages[0]["content"], str) or not messages[0]["content"].strip()):
            raise ValueError(f"Invalid {field} message")
    prompt, completion = row["prompt"], row["completion"]
    prefix = template.render(messages=prompt, add_generation_prompt=True, enable_thinking=False)
    text = template.render(messages=prompt + completion, add_generation_prompt=False, enable_thinking=False)
    prefix_ids = tokenizer.encode(prefix, add_special_tokens=False).ids
    full_ids = tokenizer.encode(text, add_special_tokens=False).ids
    target = completion[0]["content"]
    if (text != prefix + target + "<|im_end|>\n" or full_ids[:len(prefix_ids)] != prefix_ids
            or prefix_ids.count(CHAT_END) != 1 or full_ids.count(CHAT_END) != 2):
        raise ValueError("Qwen render changed the prompt prefix or complete target")
    tail = full_ids[len(prefix_ids):]
    stop = tail.index(CHAT_END)
    if (tokenizer.decode(tail[:stop], skip_special_tokens=False) != target
            or tokenizer.decode(tail[stop + 1:], skip_special_tokens=False) != "\n"):
        raise ValueError("Qwen target or end-of-message token changed during tokenization")
    if len(full_ids) > limit:
        raise ValueError(f"Rendered row has {len(full_ids)} tokens, above the {limit}-token screen")
    return {"prompt": len(prefix_ids), "target_with_end": stop + 1, "full": len(full_ids)}


def duplicate_key(case):
    dossier = case["input"]

    def normalized(value):
        return " ".join(unicodedata.normalize("NFKC", value).casefold().split())

    return stable_hash([normalized(dossier["task"]), sorted(normalized(f["text"]) for f in dossier["facts"])])


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


SPLITS = {"train", "validation", "test"}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_packet(path, expected_digest):
    data = path.read_bytes()
    if sha256(data) != expected_digest:
        raise ValueError(f"Changed qualification packet or frozen split: {path.name}")
    return json.loads(data)


def frozen_cases(rows):
    cases, groups, dossiers = {}, {}, set()
    for row in rows:
        pin, group, split = row["case"], row["group"], row["split"]
        dossier = row["dossier_sha256"]
        if split not in SPLITS or not group or pin in cases or dossier in dossiers:
            raise ValueError(f"Invalid split or duplicate case or dossier: {pin}")
        if groups.setdefault(group, split) != split:
            raise ValueError(f"Case family crosses splits: {group}")
        cases[pin] = row
        dossiers.add(dossier)
    for pin, row in cases.items():
        parent = row["variant_of"]
        if parent is not None and (parent == pin or parent not in cases
                                   or cases[parent]["variant_of"] is not None
                                   or cases[parent]["group"] != row["group"]):
            raise ValueError(f"Variant does not link to a base case in its family: {pin}")
    return cases


def qualified_row(entry, frozen, template, tokenizer):
    case, answer, explanation = (entry[key] for key in ("case", "answer", "explanation"))
    pin = record_key(case)
    review, rights = entry["review"], entry["rights"]
    targets = pin_records((case, answer, explanation))
    if (case["group"] != frozen["group"] or duplicate_key(case) != frozen["dossier_sha256"]
            or targets[pin] != frozen["case_sha256"]):
        raise ValueError(f"Case differs from the frozen split: {pin}")
    if (answer["scenario"] != pin or explanation["scenario"] != pin
            or explanation["reference"] != record_key(answer) or review["decision"] != "accepted"
            or review["independent"] is not True or review["targets"] != targets):
        raise ValueError(f"Independently accepted case, answer and explanation required: {pin}")
    if (entry["open_holds"] != [] or rights["decision"] != "cleared" or rights["targets"] != targets
            or not re.fullmatch(r"[0-9a-f]{64}", rights["evidence_sha256"])):
        raise ValueError(f"Rights clearance and zero open holds required: {pin}")

    excerpts, editions = entry["excerpts"], entry["editions"]
    if (set(case["input"]["sources"]) != editions.keys()
            or any(excerpt["source"] not in editions for excerpt in excerpts.values())):
        raise ValueError(f"Evidence does not match the admitted source editions: {pin}")
    row = project(case, answer, explanation, excerpts, editions)
    line = (json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode()
    return line, {
        "case": pin,
        "group": frozen["group"],
        "variant_of": frozen["variant_of"],
        "targets": targets,
        "review_sha256": stable_hash(review),
        "rights_evidence_sha256": rights["evidence_sha256"],
        "sources": sorted(editions),
        "tokens": format_counts(row, template, tokenizer),
        "jsonl_line_sha256": sha256(line),
    }


def export(packet, packet_sha256, frozen_split, qwen_files, output):
    approved = read_packet(packet, packet_sha256)
    split = approved["split"]
    if split not in SPLITS:
        raise ValueError(f"Invalid dataset split: {split}")
    frozen_sha = approved["frozen_split_sha256"]
    frozen = frozen_cases(read_packet(frozen_split, frozen_sha)["cases"])
    selected = {pin for pin, row in frozen.items() if row["split"] == split}
    entries = approved["cases"]
    pins = [record_key(entry["case"]) for entry in entries]
    if not selected or len(pins) != len(selected) or set(pins) != selected:
        raise ValueError("The qualification packet must cover exactly one frozen split")

    template, tokenizer = load_qwen(qwen_files)
    lines, rows = [], []
    for pin, entry in zip(pins, entries, strict=True):
        line, row = qualified_row(entry, frozen[pin], template, tokenizer)
        lines.append(line)
        rows.append(row)

    filename = f"{split}.jsonl"
    data = b"".join(lines)
    manifest = {
        "format": "tax-law-dataset-1", "split": split,
        "qualification_packet_sha256": packet_sha256, "frozen_split_sha256": frozen_sha,
        "student": {"model": QWEN, "revision": QWEN_REVISION, "file_sha256": QWEN_FILES},
        "files": {filename: sha256(data)}, "rows": rows,
    }
    # Validate the whole split first. A manifest is written only after its data file.
    output.mkdir(mode=0o700)
    for name, content in ((filename, data), ("manifest.json", json_bytes(manifest))):
        with (output / name).open("xb") as stream:
            stream.write(content)
    return output


# Archived release 20261214-t4-export-001.
LOT_ROOT = Path("artifacts/reasoning-foundry/tax-law")
EDITION = "20261210-t3-cases-001"
PLAN = Path("doc/tax-law-pilot-1-training-plan.md")
APPROVAL_HEADING = "**Owner approval, 14 December 2026.**"
APPROVAL_SHA = "cd4e6741cddba1d709ec8b8fa1f8230cf9a2ed8b1460fd07a795398265307a72"
GATE_SHA = "26b9af59eb6f66a4c54262bcb606e9e9936efa366dff3d7392c7a84099c33003"
USE = "private Qwen3.5-9B pilot dataset export"


def verify_owner_approval(plan):
    paragraphs = plan.split("\n\n")
    matches = [p for p in paragraphs if p.startswith(APPROVAL_HEADING)]
    if len(matches) != 1 or hashlib.sha256(matches[0].encode()).hexdigest() != APPROVAL_SHA:
        raise PermissionError("Missing or changed Section 6 owner approval")


def case_snapshot(row):
    return {key: row[key] for key in ("scenario", "sha256", "group", "split", "variant_of", "task", "task_sha256")}


def verify_split(lineage, frozen):
    public = {row["scenario"]: case_snapshot(row) for row in frozen if row["split"] in {"train", "dev"}}
    sealed = [row for row in frozen if row["split"] == "test"]
    if (len(public) + len(sealed) != len(frozen)
            or len(public) != len(lineage)
            or public != {row["scenario"]: case_snapshot(row) for row in lineage}
            or set(public).intersection(row["scenario"] for row in sealed)):
        raise ValueError("Cases differ from the frozen split")
    groups = {}
    for row in frozen:
        group, split = row["group"], row["split"]
        if groups.setdefault(group, split) != split:
            raise ValueError(f"Split overlap in {group}")
    for row in public.values():
        if row["variant_of"] and public[row["variant_of"]]["group"] != row["group"]:
            raise ValueError(f"Variant left its frozen group: {row['scenario']}")
    return len(sealed)


def referral_index(referrals, records):
    result = {}
    for referral in referrals:
        check_pins(referral["targets"], records)
        if referral["expert_decision"] is None or referral["training_eligible"] is not True:
            for task in referral["targets"]:
                if records[task]["kind"] != "opportunity":
                    raise ValueError(f"Expert referral does not target a task: {task}")
                result.setdefault(task, []).append(referral["id"])
    return result


def selection(split, task_pins, referrals):
    matches = {task: referrals[task] for task in task_pins if task in referrals}
    reasons = []
    if split != "train":
        reasons.append("nontraining_split")
    if matches:
        reasons.append("open_expert_referral")
    return reasons, matches


def qualify(lineage, edition, referrals, source_evidence, template, tokenizer):
    records, answers, decisions, explanations, _ = edition
    duplicates = Counter(duplicate_key(records[row["scenario"]]) for row in lineage)
    ledger, pins, lines = [], [], []
    for row in lineage:
        case_pin, answer_pin = row["scenario"], row["reference"]
        case, answer, explanation = records[case_pin], answers[answer_pin], explanations[case_pin]
        tasks = case["opportunities"]
        reasons, matched = selection(row["split"], tasks, referrals)
        check_pins({row["task"]: row["task_sha256"], row["model"]: row["model_sha256"]}, records)
        if (row["task"] not in tasks or row["model"] != case["model"]
                or row["sources"] != case["input"]["sources"]
                or set(row["knowledge"]) != set(records[row["task"]]["knowledge"])
                or set(row["passages"]) != set(answer["passages"]) or row["topic"] not in case["typology"]):
            raise ValueError(f"Inconsistent lineage for {case_pin}")
        entry = {
            "case": case_pin, "group": row["group"], "split": row["split"], "task": row["task"],
            "topic": row["topic"], "difficulty": row["level"],
            "operations": [p for p in case["typology"] if records[p]["dimension"] == "category"],
            "review": row["decision"], "targets": decisions[answer_pin]["targets"],
            "referrals": matched, "candidate": not reasons, "reasons": reasons, "eligible": False,
        }
        ledger.append(entry)
        if reasons:
            continue
        if duplicates[duplicate_key(case)] > 1:
            reasons.append("duplicate_dossier")
            continue
        excerpts = {pin: record for pin, record in sorted(records.items())
                    if record["kind"] == "passage" and record["source"] in row["sources"]}
        try:
            item = project(case, answer, explanation, excerpts, source_evidence)
            line = (json.dumps(item, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode()
            counts = format_counts(json.loads(line), template, tokenizer)
        except ValueError as exc:
            reasons.append(str(exc))
            continue
        lines.append(line)
        entry.update(eligible=True, tokens=counts)
        dependencies = set(tasks + row["knowledge"] + row["sources"] + case["typology"] + [row["model"]]) | excerpts.keys()
        pins.append({
            "row": len(lines), "jsonl_line_sha256": hashlib.sha256(line).hexdigest(),
            "case": case_pin, "group": row["group"], "split": row["split"], "variant_of": row["variant_of"],
            "triple": entry["targets"], "decision": {row["decision"]: row["decision_sha256"]},
            "dependencies": pin_records(records[p] for p in sorted(dependencies)),
            "origins": {"case": case["origin"], "answer": answer["origin"]},
            "sources": row["sources"], "tokens": counts,
        })
    return ledger, pins, b"".join(lines)


def coverage(ledger, manifest_rows, edition, sealed):
    eligible = [r for r in ledger if r["eligible"]]
    tokens = [r["tokens"]["full"] for r in eligible]
    records = edition.published
    counts = {
        "train": sum(r["split"] == "train" for r in ledger),
        "train_open_referral": sum(r["split"] == "train" and bool(r["referrals"]) for r in ledger),
        "development": sum(r["split"] == "dev" for r in ledger),
        "sealed_evaluation": sealed, "candidates": sum(r["candidate"] for r in ledger),
        "examples": len(eligible), "cases": len(eligible),
        "groups": len({r["group"] for r in eligible}), "tasks": len({r["task"] for r in eligible}),
        "topics": len({r["topic"] for r in eligible}),
        "rules": len({p for r in manifest_rows for p in r["dependencies"] if records[p].get("category") == "rule"}),
    }
    by_topic = {}
    for topic in sorted({r["topic"] for r in ledger}):
        rows = [r for r in ledger if r["topic"] == topic]
        kept = [r for r in rows if r["eligible"]]
        by_topic[records[topic]["label"]] = {
            "training_cases": sum(r["split"] == "train" for r in rows),
            "candidates": sum(r["candidate"] for r in rows),
            "qualified_examples": len(kept), "tasks": len({r["task"] for r in kept}),
        }
    return {
        "counts": counts, "by_topic": by_topic, "by_difficulty": Counter(r["difficulty"] for r in eligible),
        "by_operation": Counter(records[p]["label"] for r in eligible for p in r["operations"]),
        "tokens": {"total": sum(tokens), "min": min(tokens, default=0), "max": max(tokens, default=0),
                   "prompt": sum(r["tokens"]["prompt"] for r in eligible),
                   "target_with_end": sum(r["tokens"]["target_with_end"] for r in eligible)},
    }


def replay_20261214_t4_export_001(run_id, qwen_files):
    from knowledge_foundry.applications.contributors.case_edition import read_case_edition
    from knowledge_foundry.applications.contributors.published_catalog import CASE_EDITION_SHA256

    if not re.fullmatch(r"[0-9]{8}-t4-[a-z0-9-]+-[0-9]{3}", run_id):
        raise ValueError("Expected a versioned T4 run ID")
    root = REPOSITORY_ROOT.resolve()
    lots = root / LOT_ROOT
    if lots.resolve(strict=True) != lots:
        raise ValueError("Export requires the repository's local Tax Law lots directory")
    output, folder = lots / run_id, lots / EDITION
    if output.exists() or output.is_symlink() or folder.resolve(strict=True) != folder:
        raise ValueError("Use a new local run directory and the original T3 edition")

    plan = (root / PLAN).read_text(encoding="utf-8")
    verify_owner_approval(plan)
    gate = json.loads(pinned_bytes(folder / "gate.json", GATE_SHA))
    if (gate["edition"], gate["stage"], gate["execution"], gate["gate"], gate["manifest_sha256"]) != (
            EDITION, "T3", "completed", "accepted", CASE_EDITION_SHA256):
        raise ValueError("T3 acceptance does not match the approved edition")
    edition = read_case_edition(folder, CASE_EDITION_SHA256)
    content_pins = json.loads(pinned_bytes(folder / "manifest.json", CASE_EDITION_SHA256))["files"]

    def read(name):
        return json.loads(pinned_bytes(folder / name, content_pins[name]))

    lineage, prior = read("lineage.json"), read("provenance.json")
    frozen_file = lots / prior["t3"]["lot"] / "split-manifest.json"
    frozen_sha = prior["t3"]["lineage_file_sha256"]
    frozen = json.loads(pinned_bytes(frozen_file, frozen_sha))
    sealed = verify_split(lineage, frozen["lineage"])

    t2 = read("intake/release.json")
    if stable_hash(t2) != prior["t2"]["sha256"]:
        raise ValueError("Changed documentary dependency release")
    check_pins(t2["records"], edition.published)
    referrals = referral_index(read("expert-holds.json"), edition.published)
    sources = {}
    source_pins = read("source-pins.json")
    for entry in read("provenance/discovery/intake/editions.json"):
        for pin in entry["receipt"].get("inputs", []):
            source = edition.published[pin]
            if source["sha256"] != entry["sha256"] or source["uri"] != entry["uri"]:
                raise ValueError(f"Source attribution differs from admitted edition {pin}")
            sources[pin] = {
                **source_pins[pin], "edition": source["edition"], "publisher": source["publisher"],
                "source": "LEGI", "uri": source["uri"], "effective_from": entry["date_from"],
                "effective_through": entry["date_until"], "retrieved_on": source["retrieved_on"],
            }
    if sources.keys() != source_pins.keys():
        raise ValueError("Incomplete LEGI edition attribution")

    template, tokenizer = load_qwen(qwen_files)
    ledger, row_pins, data = qualify(lineage, edition, referrals, sources, template, tokenizer)
    report = coverage(ledger, row_pins, edition, sealed)
    counts = report["counts"]
    protocol = read("review/protocol.json")
    manifest = {
        "format": "tax-law-sft-1", "run": run_id, "scope": USE, "stage": "T4",
        "owner_approval": {"plan": f"{PLAN}#t4--training-data-qualification-and-export",
                           "paragraph_sha256": APPROVAL_SHA},
        "t3": {"edition": str((LOT_ROOT / EDITION)), "manifest_sha256": CASE_EDITION_SHA256,
               "gate_sha256": GATE_SHA, "lineage_sha256": content_pins["lineage.json"],
               "decisions_sha256": content_pins["review/decisions.json"]},
        "frozen_split": {"metadata": str(frozen_file.relative_to(root)), "sha256": frozen_sha,
                         "freeze_sha256": frozen["freeze_sha256"]},
        "referral_queue_sha256": content_pins["expert-holds.json"],
        "documentary_dependencies": prior["t2"],
        "generation": {"provenance_sha256": content_pins["provenance.json"],
                       "review_protocol_sha256": content_pins["review/protocol.json"],
                       "explanation_author": protocol["explanation_author"],
                       "reviewer": protocol["reviewer_session"],
                       "t4_model_and_effort": "unverified"},
        "source_licence_evidence": "https://www.data.gouv.fr/datasets/legi-codes-lois-et-reglements-consolides",
        "t3_source_rights_sha256": content_pins["source-rights.md"],
        "sources": sources,
        "student": {"model": QWEN, "revision": QWEN_REVISION, "file_sha256": QWEN_FILES,
                    "enable_thinking": False, "end_id": CHAT_END, "max_tokens": TOKEN_LIMIT,
                    "versions": {package: version(package) for package in ("jinja2", "tokenizers")}},
        "projection": "one contextual documentary example per case, with all catalog excerpts from the case's allowed editions",
        "git_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
        "exporter_sha256": file_hash(Path(__file__)),
        "rows": row_pins,
    }
    files = {"eligibility-ledger.json": json_bytes(ledger), "coverage.json": json_bytes(report)}
    if data:
        files["sft.jsonl"] = data
    manifest["files"] = {name: hashlib.sha256(content).hexdigest() for name, content in files.items()}
    files["manifest.json"] = json_bytes(manifest)
    files["gate.json"] = json_bytes({
        "run": run_id, "stage": "T4", "execution": "completed",
        "gate": "accepted" if data else "withheld", "scope": USE,
        "manifest_sha256": hashlib.sha256(files["manifest.json"]).hexdigest(),
        "counts": counts, "paid_usage": 0, "external_transfer": False, "training_started": False,
        "trainer_validation": "T5", "sealed_case_or_answer_files_opened": 0,
    })
    # Claim a private run directory without overwriting an earlier result. Write the gate last.
    output.mkdir(mode=0o700)
    for name, content in files.items():
        with (output / name).open("xb") as stream:
            stream.write(content)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Use export for new runs.")
    commands = parser.add_subparsers(dest="command", required=True)

    export_parser = commands.add_parser("export", help="Export a qualified split for a new run")
    export_parser.add_argument("--packet", required=True, type=Path, help="Qualified case packet for one split")
    export_parser.add_argument("--packet-sha256", required=True, help="Approved packet digest from the qualification ledger")
    export_parser.add_argument("--frozen-split", required=True, type=Path, help="Frozen case and family metadata")
    export_parser.add_argument("--qwen-files", required=True, type=Path, help="Pinned tokenizer and template files")
    export_parser.add_argument("--output", required=True, type=Path, help="New private directory for this split")

    replay_parser = commands.add_parser(
        "replay-20261214-t4-export-001", help="Replay only the archived release 20261214-t4-export-001",
    )
    replay_parser.add_argument("--run-id", required=True, help="Unused run ID for the replay output")
    replay_parser.add_argument("--qwen-files", required=True, type=Path, help="Pinned tokenizer and template files")

    args = parser.parse_args(argv)
    if args.command == "export":
        output = export(args.packet, args.packet_sha256, args.frozen_split, args.qwen_files, args.output)
    else:
        output = replay_20261214_t4_export_001(args.run_id, args.qwen_files)
    print(output)


if __name__ == "__main__":
    main()
