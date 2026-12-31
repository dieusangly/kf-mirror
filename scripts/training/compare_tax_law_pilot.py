"""Generate and score the private paired Tax Law T5 benchmark."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import random
import re
import secrets
from statistics import mean, quantiles
import subprocess
import sys

if not __package__:
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root), str(root / "src")]

from scripts.training.export_tax_law_dataset import LOT_ROOT, QWEN, QWEN_REVISION, pinned_bytes
from scripts.training.tax_law_inference import CONTEXT, MAX_NEW, SEED, generate_answer, local_server, tokenize_prompts
from knowledge_foundry.reasoning_foundry.sources import xml_document
from knowledge_foundry.shared.hashing import stable_hash
from knowledge_foundry.shared.paths import REPOSITORY_ROOT


LOTS = REPOSITORY_ROOT / LOT_ROOT
FROZEN = LOTS / "20261207-t3-001"
ADAPTER = LOTS / "20261215-t5-finetune-001/pilot"
BENCHMARK_SHA = "b20eacfe3dd3c1d5d71a716387a05f5c40eab3fea438bf4ebd1957154d30589c"
SPLIT_SHA = "941739c4f6a57c5911dc3c7382fc5d17ce42f2d77b17b922e512a69e810544de"
ADAPTER_SHA = "b1b507694a9eab5c47ca469736db013af3a1f4275429fc3e98a06a49ec8cb592"
PHASES = ("pilot", "expansion")
ARMS = {"base": 0.0, "t5": 1.0}
EFFECT_THRESHOLD = 0.5
CRITERIA = ("decision", "facts_and_applicability", "source_fidelity", "uncertainty_and_scope")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pending.replace(path)


def read_json(path):
    return json.loads(path.read_bytes())


def article_text(content):
    article = xml_document(content)
    if article.tag != "ARTICLE":
        raise ValueError("Expected a sealed LEGI article")
    edition = article.find("META/META_SPEC/META_ARTICLE")
    title = article.findtext("CONTEXTE/TEXTE/TITRE_TXT")
    identifier = article.findtext("META/META_COMMUN/ID")
    header = (
        f"{title}, article {edition.findtext('NUM')} "
        f"(LEGI/DILA, {identifier}, du {edition.findtext('DATE_DEBUT')} "
        f"au {edition.findtext('DATE_FIN')})"
    )
    blocks = []
    for path in ("BLOC_TEXTUEL/CONTENU", "NOTA/CONTENU"):
        block = article.find(path)
        if block is None:
            continue
        # Preserve the line breaks in the published provision and its notes.
        for element in block.iter("br", "p"):
            element.tail = "\n" + (element.tail or "")
        text = "".join(block.itertext()).strip()
        if text:
            blocks.append(text if path.startswith("BLOC") else "Nota\n" + text)
    if not blocks:
        raise ValueError(f"{identifier} has no article text")
    return "\n".join([header, *blocks])


def render_dossier(row, editions):
    facts = "\n".join(f"[{fact['id']}] {fact['text']}" for fact in row["facts"])
    evidence = "\n\n".join(f"[{pin}] {editions[pin]}" for pin in row["sources"])
    return "\n\n".join([
        row["scope"], f"Juridiction : {row['jurisdiction']}\nDate de référence : {row['assessment_date']}",
        f"Faits\n{facts}", f"Textes de référence\n{evidence}", f"Question\n{row['task']}",
        "Répondez en français. Justifiez votre conclusion à partir des faits et des subdivisions "
        "applicables des textes fournis. Indiquez les pièces ou textes manquants si nécessaire.",
    ])


def sealed_benchmark():
    manifest = json.loads(pinned_bytes(FROZEN / "benchmark/manifest.json", BENCHMARK_SHA))
    seals = {
        phase: json.loads(pinned_bytes(FROZEN / f"benchmark/{phase}/seal.json", manifest["seals"][phase]))
        for phase in PHASES
    }
    return manifest, seals


def load_dossiers():
    manifest, seals = sealed_benchmark()
    split = json.loads(pinned_bytes(FROZEN / "split-manifest.json", SPLIT_SHA))
    if manifest["training_allowed"] or manifest["split_freeze"] != split["freeze_sha256"]:
        raise ValueError("Unexpected frozen split policy")
    lineage = {row["scenario"].split("@")[0]: row for row in split["lineage"] if row["split"] == "test"}
    prompts = {}
    for phase, seal in seals.items():
        prefix = f"benchmark/{phase}/test"

        def blind_file(name):
            relative = f"{prefix}/{name}"
            return pinned_bytes(FROZEN / relative, seal["files"][relative])

        rows = json.loads(blind_file("inputs.json"))
        groups = set()
        for row in rows:
            case = row["case_id"]
            meta = lineage[case]
            if case in prompts or meta["training_eligible"] or row["sources"] != meta["sources"]:
                raise ValueError(f"Unexpected sealed case or source list: {case}")
            editions = {pin: article_text(blind_file(f"{pin}.xml")) for pin in row["sources"]}
            prompts[case] = render_dossier(row, editions)
            groups.add(meta["group"])
        if groups != set(seal["groups"]) or seal["freeze"] != split["freeze_sha256"]:
            raise ValueError(f"Unexpected groups in the {phase} seal")
    if (prompts.keys() != lineage.keys() or len(prompts) != manifest["cases"]
            or {row["group"] for row in lineage.values()} != set(manifest["groups"])):
        raise ValueError("The blind packets do not cover the frozen benchmark")
    return prompts, lineage


def run_manifest(args, prompts, tokens):
    if digest(ADAPTER / "adapter_model.safetensors") != ADAPTER_SHA:
        raise ValueError("The original T5 pilot adapter has changed")
    adapter_config = read_json(ADAPTER / "adapter_config.json")
    if (adapter_config["base_model_name_or_path"], adapter_config["revision"]) != (QWEN, QWEN_REVISION):
        raise ValueError("Unexpected T5 adapter base checkpoint")
    return {
        "benchmark_sha256": BENCHMARK_SHA, "split_sha256": SPLIT_SHA,
        "base_checkpoint": QWEN, "base_revision": QWEN_REVISION, "original_lora_sha256": ADAPTER_SHA,
        "gguf_sha256": digest(args.model), "gguf_lora_sha256": digest(args.lora),
        "server_sha256": digest(args.llama_server),
        "server_version": subprocess.check_output(
            [str(args.llama_server), "--version"], stderr=subprocess.STDOUT, text=True,
        ).strip(),
        "code_revision": subprocess.check_output(
            ["git", "-C", str(REPOSITORY_ROOT), "rev-parse", "HEAD"], text=True,
        ).strip(),
        "comparison_script_sha256": digest(Path(__file__)),
        "inference_script_sha256": digest(Path(__file__).with_name("tax_law_inference.py")),
        "inference": {
            "device": "cpu", "threads": args.threads, "context": CONTEXT,
            "max_new_tokens": args.max_new_tokens, "temperature": 0, "seed": SEED, "enable_thinking": False,
        },
        "protocol": {"metric": "mean group score out of 4", "practical_threshold": EFFECT_THRESHOLD},
        "prompts": {case: {"sha256": stable_hash(prompts[case]), "tokens": len(ids)}
                    for case, ids in tokens.items()},
    }


def generate(args, output):
    prompts, _ = load_dossiers()
    tokens = tokenize_prompts(prompts, args.qwen_files, args.max_new_tokens)
    config = run_manifest(args, prompts, tokens)
    output.mkdir(mode=0o700, exist_ok=True)
    lock = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run_generation(args, output, prompts, tokens, config)
    finally:
        os.close(lock)


def run_generation(args, output, prompts, tokens, config):
    if (output / "manifest.json").exists():
        saved = read_json(output / "manifest.json")
        key = read_json(output / "model-key.json")
        if saved["settings"] != config or saved["model_key_sha256"] != stable_hash(key):
            raise ValueError("Run settings changed. Use a new run ID")
    else:
        (output / "responses").mkdir(mode=0o700, exist_ok=True)
        key = {}
        for case in prompts:
            arms = list(ARMS)
            secrets.SystemRandom().shuffle(arms)
            key[case] = {secrets.token_hex(8): arm for arm in arms}
        write_json(output / "model-key.json", key)
        write_json(output / "manifest.json", {
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "settings": config, "model_key_sha256": stable_hash(key),
        })

    pending = [
        (case, label, arm, output / "responses" / f"{label}.json")
        for case, labels in key.items() for label, arm in labels.items()
        if not (output / "responses" / f"{label}.json").exists()
    ]
    if pending:
        with local_server(args.llama_server, args.model, args.lora, args.threads, output / "server.log") as (
            request, adapter,
        ):
            for case, label, arm, target in pending:
                answer = generate_answer(request, tokens[case], adapter, ARMS[arm], args.max_new_tokens)
                write_json(target, {"case": case, **answer})
                seconds = (answer["timings"]["prompt_ms"] + answer["timings"]["predicted_ms"]) / 1000
                print(f"{case}/{label}: {len(answer['tokens'])} tokens, {answer['stop']}, {seconds:.1f} s", flush=True)

    candidates = []
    for case, labels in key.items():
        responses = {}
        for label in labels:
            response = read_json(output / "responses" / f"{label}.json")
            if response["case"] != case:
                raise ValueError(f"Saved response does not belong to {case}")
            responses[label] = response["answer"]
        candidates.append({"case": case, "prompt": prompts[case], "responses": responses})
    write_json(output / "candidates.json", candidates)
    print(f"{len(candidates)} paired cases saved in {output / 'candidates.json'}")


def review(output):
    candidates = read_json(output / "candidates.json")
    manifest, seals = sealed_benchmark()
    rubric = pinned_bytes(FROZEN / "benchmark/rubric.md", manifest["rubric"]).decode()
    references = {}
    for phase, seal in seals.items():
        name = f"benchmark/{phase}/scoring.json"
        for row in json.loads(pinned_bytes(FROZEN / name, seal["files"][name])):
            references[row["scenario"]["id"]] = row
    write_json(output / "review-packet.json", {
        "rubric": rubric,
        "cases": [case | {"sealed_evidence": references[case["case"]]} for case in candidates],
    })
    if not (output / "grades.template.json").exists():
        write_json(output / "grades.template.json", {
            "candidates_sha256": stable_hash(candidates), "reviewer": "",
            "grades": {
                label: {"criteria": dict.fromkeys(CRITERIA), "critical_error": None, "notes": ""}
                for case in candidates for label in case["responses"]
            },
        })


def score_groups(groups):
    totals = {arm: mean(row[arm] for row in groups) for arm in ARMS}
    deltas = [row["t5"] - row["base"] for row in groups]
    rng = random.Random(SEED)
    draws = [mean(rng.choices(deltas, k=len(deltas))) for _ in range(10_000)]
    interval = quantiles(draws, n=40, method="inclusive")
    return {
        "groups": len(groups), **totals, "delta_t5_minus_base": mean(deltas),
        "paired_bootstrap_95pct": [interval[0], interval[-1]],
        "improved": sum(delta > 0 for delta in deltas), "tied": deltas.count(0),
        "regressed": sum(delta < 0 for delta in deltas),
    }


def scores_by(rows, dimension):
    buckets = defaultdict(list)
    for row in rows:
        buckets[row[dimension]].append(row)
    return {
        value: {"count": len(bucket), **{arm: mean(row[arm] for row in bucket) for arm in ARMS}}
        for value, bucket in sorted(buckets.items())
    }


def compare(output, grades_path):
    candidates = read_json(output / "candidates.json")
    review_doc = read_json(grades_path)
    grades = review_doc["grades"]
    expected = {label for case in candidates for label in case["responses"]}
    if (review_doc["candidates_sha256"] != stable_hash(candidates)
            or not review_doc["reviewer"].strip() or grades.keys() != expected):
        raise ValueError("Grades must cover every blinded candidate in this run")
    for grade in grades.values():
        if (grade["criteria"].keys() != set(CRITERIA)
                or any(type(value) is not int or value not in (0, 1) for value in grade["criteria"].values())
                or not grade["notes"].strip()
                or (grade["critical_error"] is not None and not grade["critical_error"].strip())):
            raise ValueError("Each candidate requires four 0/1 criteria and a rationale")
    manifest = read_json(output / "manifest.json")
    key = read_json(output / "model-key.json")
    if manifest["model_key_sha256"] != stable_hash(key):
        raise ValueError("Blinding key changed")
    prompts, lineage = load_dossiers()
    if (len(candidates) != len(prompts) or {row["case"] for row in candidates} != prompts.keys()
            or any(row["prompt"] != prompts[row["case"]] for row in candidates)):
        raise ValueError("Candidates do not cover the frozen prompts")

    groups = defaultdict(list)
    cases = []
    for candidate in candidates:
        case = candidate["case"]
        meta = lineage[case]
        arms = {}
        for label, arm in key[case].items():
            grade = grades[label]
            response = read_json(output / "responses" / f"{label}.json")
            if response["case"] != case or response["answer"] != candidate["responses"][label]:
                raise ValueError(f"{case}: graded answer differs from the saved generation")
            points = sum(grade["criteria"].values())
            arms[arm] = grade | {"points": points, "full_pass": points == 4 and grade["critical_error"] is None,
                                 "response_id": label, "stop": response["stop"]}
        row = {"case": case, "group": meta["group"], "topic": meta["topic"], "difficulty": meta["level"], **arms}
        cases.append(row)
        groups[meta["group"]].append(row)
    group_rows = [
        {"group": group, "topic": rows[0]["topic"], "case_count": len(rows),
         **{arm: mean(row[arm]["points"] for row in rows) for arm in ARMS}}
        for group, rows in groups.items()
    ]
    overall = score_groups(group_rows)
    report = {
        "reviewer": review_doc["reviewer"], "grades_sha256": digest(grades_path),
        "overall": overall, "practical_threshold": EFFECT_THRESHOLD,
        "observed_delta_meets_threshold": overall["delta_t5_minus_base"] >= EFFECT_THRESHOLD,
        "by_topic": scores_by(group_rows, "topic"),
        "by_difficulty": scores_by(
            [{"difficulty": row["difficulty"], **{arm: row[arm]["points"] for arm in ARMS}} for row in cases],
            "difficulty",
        ),
        "full_passes": {arm: sum(row[arm]["full_pass"] for row in cases) for arm in ARMS},
        "critical_errors": {arm: sum(row[arm]["critical_error"] is not None for row in cases) for arm in ARMS},
        "groups": group_rows, "cases": cases,
    }
    write_json(output / "comparison.json", report)
    print(json.dumps({"overall": overall, "full_passes": report["full_passes"]}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="Verify and tokenize the blind packets without loading weights")
    check.add_argument("--qwen-files", required=True, type=Path)
    generation = sub.add_parser("generate", help="Run both arms and save blinded candidates")
    for name in ("qwen-files", "llama-server", "model", "lora"):
        generation.add_argument(f"--{name}", type=lambda path: Path(path).resolve(strict=True), required=True)
    for command in (check, generation):
        command.add_argument("--max-new-tokens", type=int, default=MAX_NEW,
                             help="Maximum answer tokens per arm (default: %(default)s)")
    generation.add_argument("--threads", type=int, default=6)
    grading = sub.add_parser("review", help="Prepare the sealed, blinded evaluator packet")
    scoring = sub.add_parser("compare", help="Unblind complete rubric grades and aggregate the pairs")
    scoring.add_argument("--grades", required=True, type=Path)
    for command in (generation, grading, scoring):
        command.add_argument("--run-id", required=True)
    args = parser.parse_args()
    if args.command in ("check", "generate") and args.max_new_tokens < 1:
        parser.error("--max-new-tokens must be positive")
    if args.command == "check":
        prompts, _ = load_dossiers()
        tokens = tokenize_prompts(prompts, args.qwen_files, args.max_new_tokens)
        print(json.dumps({case: len(ids) for case, ids in tokens.items()}))
        return
    if not re.fullmatch(r"[0-9]{8}-t5-comparison-[0-9]{3}", args.run_id):
        parser.error("Use YYYYMMDD-t5-comparison-NNN as the run ID")
    output = LOTS / args.run_id
    if output.is_symlink() or output.parent.resolve(strict=True) != output.parent:
        parser.error("Use the local Tax Law lots directory")
    if args.command == "generate":
        if args.threads < 1:
            parser.error("--threads must be positive")
        generate(args, output)
    elif args.command == "review":
        review(output)
    else:
        compare(output, args.grades)


if __name__ == "__main__":
    main()
