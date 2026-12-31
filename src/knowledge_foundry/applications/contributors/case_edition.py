"""Verify the archived Pilot 1 export inputs and the Pilot 4 consultation edition."""

from hashlib import sha256
import json
from typing import NamedTuple

from knowledge_foundry.reasoning_foundry.contracts import check_pins, pin_records, record_key
from knowledge_foundry.reasoning_foundry.sources import resolve_passage
from knowledge_foundry.shared.hashing import file_hash, stable_hash
from knowledge_foundry.shared.paths import run_path

from .case_catalog import project_cases


class CaseEdition(NamedTuple):
    published: dict
    answers: dict
    decisions: dict
    explanations: dict
    catalog: dict


def pinned_bytes(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Fichier de l’édition fiscale incorrect · {path.name}")
    return raw


def typology(identity, dimension, label, definition, parents):
    return dict(id=identity, version=1, kind="typology", dimension=dimension, label=label,
                definition=definition, scope="Fiscalité française au 31 décembre 2024",
                parents=parents, related=[], typology=parents)


def add_record(records, row):
    pin = record_key(row)
    if records.setdefault(pin, row) != row:
        raise ValueError(f"Versions fiscales incompatibles · {pin}")
    return pin


def _qualified_cases(folder, manifest, training, reviews, selection):
    """Join T1 dossiers and answers to their final T2 reviews in Trial D export order."""
    inputs = manifest["inputs"][training.name]
    review_files = manifest["inputs"][reviews.name]
    packet = json.loads(pinned_bytes(training / "training/train.packet.json", inputs["training/train.packet.json"]))
    if (manifest["stage"] != "T3" or manifest["trial"] != "D" or manifest["holds"]
            or manifest["split"] != "train" or packet["split"] != "train"
            or not manifest["reviews"]["independent_ai_reviewers"]):
        raise ValueError("Lot d’entraînement fiscal non qualifié.")
    accepted = pinned_bytes(reviews / "accepted.jsonl", review_files["accepted.jsonl"]).splitlines(keepends=True)
    exported = pinned_bytes(folder / "train-d.jsonl", manifest["files"]["train-d.jsonl"]).splitlines(keepends=True)
    batches, cases = {}, {}
    rows = zip(packet["cases"], accepted, exported, manifest["rows"], strict=True)
    for n, (row, accepted_line, exported_line, meta) in enumerate(rows, 1):
        case, answer = row["case"], row["answer"]
        pin = record_key(case)
        if pin not in selection:
            continue
        revision = json.loads(accepted_line)
        explanation = revision["explanation"]
        original = row["review"]
        if (case["split"] != "train" or row["open_holds"] or row["rights"]["decision"] != "cleared"
                or row["rights"]["targets"] != original["targets"]
                or original["decision"] != "accepted" or original["independent"] is not True
                or original["targets"] != pin_records([case, answer, row["explanation"]])
                or stable_hash(original) != meta["original_review_sha256"]):
            raise ValueError(f"Relecture fiscale incomplète · {pin}")
        if (pin in cases or meta["status"] != "qualified" or meta["n"] != n or revision["n"] != n
                or meta["case"] != pin or revision["case"] != pin or meta["answer"] != record_key(answer)
                or meta["explanation"] != record_key(explanation) or meta["targets"] != revision["targets"]
                or not revision["history"] or meta["history"] != revision["history"]
                or sha256(accepted_line).hexdigest() != meta["accepted_line_sha256"]
                or sha256(exported_line).hexdigest() != meta["jsonl_line_sha256"]):
            raise ValueError(f"Export fiscal incohérent · {pin}")

        # A rejected first round can be followed by an accepted revision.
        final = revision["history"][-1]
        name = "reviews/" + final["file"]
        if name not in batches:
            raw = pinned_bytes(run_path(reviews, name), review_files[name])
            batches[name] = {item["n"]: item for item in map(json.loads, raw.splitlines())}
        decision = batches[name][n]
        if (final["decision"] != "accepted" or decision["decision"] != "accepted"
                or final["review_sha256"] != meta["review_sha256"]
                or stable_hash(decision) != meta["review_sha256"] or decision["targets"] != meta["targets"]
                or decision["targets"] != pin_records([case, answer, explanation])
                or decision["reviewer"] != meta["reviewer"] or decision["reviewer"] != revision["reviewer"]):
            raise ValueError(f"Relecture fiscale incohérente · {pin}")
        review = decision | {"independent": True, "blind_batch": decision["reviewer"], "position": n}
        cases[pin] = row | {"explanation": explanation, "review": review}
    if cases.keys() != selection.keys():
        raise ValueError("Sélection fiscale incohérente.")
    return cases


def read_training_edition(folder, manifest_sha256, training, reviews, selection, *, prefix):
    manifest = json.loads(pinned_bytes(folder / "manifest.json", manifest_sha256))
    cases = _qualified_cases(folder, manifest, training, reviews, selection)
    sources = training / "sources"
    register_sha256 = manifest["inputs"][training.name]["sources/source-register.v1.json"]
    register = json.loads(pinned_bytes(sources / "source-register.v1.json", register_sha256))["editions"]

    published, answers, decisions, explanations = {}, {}, {}, {}
    domain = add_record(published, typology("ty-p2-droit-fiscal", "family", "Droit fiscal",
                                          "Cas pratiques de fiscalité française", []))
    checked_sources = set()
    lineage = []
    for pin, title in selection.items():
        row = cases[pin]
        case, answer, explanation, review = (row[k] for k in ("case", "answer", "explanation", "review"))
        answer_pin = record_key(answer)
        editions, excerpts = row["editions"], row["excerpts"]
        if (answer["scenario"] != pin or explanation["scenario"] != pin
                or explanation["reference"] != answer_pin
                or case["evidence_sha256"] != stable_hash([editions, excerpts])
                or set(case["input"]["sources"]) != editions.keys()):
            raise ValueError(f"Relecture fiscale incomplète · {pin}")

        for source_pin, edition in editions.items():
            key = edition["register_key"]
            registered = register[key]
            if (source_pin != f"src-{key}@1" or edition["edition_id"] != registered["edition"]
                    or any(edition[k] != registered[k] for k in (
                        "sha256", "uri", "publisher", "authority", "reuse", "from_inclusive", "until_exclusive"))):
                raise ValueError(f"Édition fiscale non épinglée · {source_pin}")
            if source_pin not in checked_sources:
                path = run_path(sources, registered["file"]).resolve(strict=True)
                if not path.is_relative_to(sources.resolve()) or file_hash(path) != edition["sha256"]:
                    raise ValueError(f"Original fiscal incorrect · {source_pin}")
                checked_sources.add(source_pin)
            add_record(published, edition | dict(id=f"src-{key}", version=1, kind="source",
                                                 path=registered["file"], jurisdiction="FR"))

        for passage_pin, excerpt in excerpts.items():
            key = editions[excerpt["source"]]["register_key"]
            number = excerpt["locator"].split()[-1]
            if (passage_pin != f"p-{key}.{number}@1"
                    or excerpt["sha256"] != register[key]["passages"][number]
                    or excerpt["sha256"] != sha256(excerpt["excerpt"].encode()).hexdigest()):
                raise ValueError(f"Passage fiscal incorrect · {passage_pin}")
            add_record(published, excerpt | dict(id=f"p-{key}.{number}", version=1, kind="passage"))

        facts = {fact["id"] for fact in case["input"]["facts"]}
        seen = set()
        for step in explanation["steps"]:
            if (not set(step["facts"]) <= facts or not set(step["depends_on"]) <= seen
                    or step["id"] in seen or not set(step["passages"]) <= excerpts.keys()):
                raise ValueError(f"Étape fiscale incohérente · {pin}/{step['id']}")
            seen.add(step["id"])
        if not seen or not set(answer["passages"]) <= excerpts.keys():
            raise ValueError(f"Explication fiscale incomplète · {pin}")

        subject = case["sujet"]
        task = case["task_id"].lower()
        topic = add_record(published, typology(f"ty-fisc-s-p2-{task.split('-')[0]}", "topic",
                                               subject, subject, [domain]))
        task_question = case["input"]["task"].split("Quelle conclusion", 1)[0].strip()
        task_label = task_question.split(" — ", 1)[-1].split(".", 1)[0]
        problem = add_record(published, typology(f"ty-p2-{task}", "problem", task_label,
                                                 task_question, [domain, topic]))
        projected = case | dict(kind="scenario", label=title, typology=[domain, topic, problem])
        add_record(published, projected)
        answers[answer_pin] = answer | {"kind": "reference"}
        explanations[pin] = explanation
        decisions[answer_pin] = review | {"date": manifest["date"]}
        lineage.append(dict(scenario=pin, sha256=stable_hash(projected), split=case["split"],
                            variant_of=case["variant_of"]))

    catalog = project_cases(published.values(), lineage, folder.name, prefix=prefix)
    return CaseEdition(published, answers, decisions, explanations, catalog)


def read_case_edition(folder, manifest_sha256):
    """Verify the frozen Pilot 1 export inputs for its original two-argument reader."""
    if file_hash(folder / "manifest.json") != manifest_sha256:
        raise ValueError("Empreinte incorrecte du manifeste des cas fiscaux.")
    manifest = json.loads((folder / "manifest.json").read_bytes())
    for name, digest in manifest["files"].items():
        path = run_path(folder, name).resolve(strict=True)
        if not path.is_relative_to(folder.resolve()) or file_hash(path) != digest:
            raise ValueError(f"Fichier de l’édition fiscale incorrect · {name}")

    def read(name):
        if name not in manifest["files"]:
            raise ValueError(f"Fichier fiscal non épinglé · {name}")
        return json.loads((folder / name).read_bytes())

    records = read("records.json")
    browse_kinds = {"scenario", "source", "passage", "typology", "vocabulary", "knowledge", "model", "opportunity"}
    if any(row["kind"] not in browse_kinds for row in records):
        raise ValueError("Version réservée dans le catalogue de consultation.")
    published = {record_key(row): row for row in records}
    answers = {record_key(row): row for row in read("answers.json")}
    explanations = {record_key(row): row for row in read("explanations.json")}
    decisions = {row["target"]: row for row in read("review/decisions.json")}
    lineage = read("lineage.json")
    catalog = read("case-catalog.json")
    if catalog != project_cases(records, lineage, folder.name, prefix="fiscal/"):
        raise ValueError("Catalogue des cas incompatible avec la lignée fiscale.")
    scenarios = {key for key, row in published.items() if row["kind"] == "scenario"}
    if (len(lineage) != len(scenarios) or {row["scenario"] for row in lineage} != scenarios
            or {row["reference"] for row in lineage} != answers.keys() or answers.keys() != decisions.keys()
            or {row["explanation"] for row in lineage} != explanations.keys()
            or any(row["split"] not in {"train", "dev"} for row in lineage)):
        raise ValueError("Couverture fiscale incohérente.")
    for row in lineage:
        case, answer, explanation = published[row["scenario"]], answers[row["reference"]], explanations[row["explanation"]]
        decision = decisions[row["reference"]]
        targets = {row["scenario"]: row["sha256"], row["reference"]: row["reference_sha256"],
                   row["explanation"]: row["explanation_sha256"]}
        if (row["group"] != case["group"] or answer["scenario"] != row["scenario"]
                or explanation["scenario"] != row["scenario"] or explanation["reference"] != row["reference"]
                or decision["decision"] != "accepted" or decision["role"] != "independent_reviewer"
                or row["decision_sha256"] != stable_hash(decision) or row["decision"] != record_key(decision)
                or decision["targets"] != targets or pin_records([case, answer, explanation]) != targets):
            raise ValueError(f"Relecture fiscale incomplète · {row['scenario']}")
        facts = {fact["id"] for fact in case["input"]["facts"]}
        seen = set()
        for step in explanation["steps"]:
            if (not set(step["facts"]) <= facts or not set(step["depends_on"]) <= seen or step["id"] in seen
                    or any(published[p]["source"] not in case["input"]["sources"] for p in step["passages"])):
                raise ValueError(f"Étape fiscale incohérente · {row['explanation']}/{step['id']}")
            seen.add(step["id"])
        if not seen:
            raise ValueError(f"Explication fiscale vide · {row['explanation']}")
    source_pins = read("source-pins.json")
    for pin, source in published.items():
        if source["kind"] == "source":
            check_pins({pin: source_pins[pin]["record_sha256"]}, published)
            if (source_pins[pin]["path"] != source["path"] or source_pins[pin]["original_sha256"] != source["sha256"]
                    or manifest["files"].get("sources/" + source["path"]) != source["sha256"]):
                raise ValueError(f"Édition fiscale non épinglée · {pin}")
        elif source["kind"] == "passage":
            resolve_passage(folder / "sources", published[source["source"]], source)
    return CaseEdition(published, answers, decisions, {row["scenario"]: row for row in explanations.values()}, catalog)
