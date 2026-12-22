"""Project selected, independently reviewed Pilot 2 training cases for consultation."""

from datetime import date
from hashlib import sha256
import json
from typing import NamedTuple

from knowledge_foundry.reasoning_foundry.contracts import pin_records, record_key
from knowledge_foundry.shared.hashing import file_hash, stable_hash
from knowledge_foundry.shared.paths import run_path

from .case_catalog import project_cases


class CaseEdition(NamedTuple):
    published: dict
    answers: dict
    decisions: dict
    explanations: dict
    catalog: dict


def read_pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Fichier de l’édition fiscale incorrect · {path.name}")
    return json.loads(raw)


def typology(identity, dimension, label, definition, parents):
    return dict(id=identity, version=1, kind="typology", dimension=dimension, label=label,
                definition=definition, scope="Fiscalité française au 31 décembre 2024",
                parents=parents, related=[], typology=parents)


def add_record(records, row):
    pin = record_key(row)
    if records.setdefault(pin, row) != row:
        raise ValueError(f"Versions fiscales incompatibles · {pin}")
    return pin


def read_case_edition(folder, reviewed_sha256, sources, register_sha256, selection, *, prefix):
    """Verify the pinned T3 training records and T1 evidence before projecting UI metadata."""
    reviewed = read_pinned(folder / "train.reviewed.json", reviewed_sha256)
    register = read_pinned(sources / "source-register.v1.json", register_sha256)["editions"]
    cases = {record_key(row["case"]): row for row in reviewed}
    if len(cases) != len(reviewed) or not selection.keys() <= cases.keys():
        raise ValueError("Sélection fiscale incohérente.")
    review_date = date.fromisoformat(folder.name[:8]).isoformat()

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
        if (case["split"] != "train" or review["decision"] != "accepted" or review["independent"] is not True
                or review["targets"] != pin_records([case, answer, explanation])
                or answer["scenario"] != pin or explanation["scenario"] != pin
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
        decisions[answer_pin] = review | {"date": review_date}
        lineage.append(dict(scenario=pin, sha256=stable_hash(projected), split=case["split"],
                            variant_of=case["variant_of"]))

    catalog = project_cases(published.values(), lineage, folder.name, prefix=prefix)
    return CaseEdition(published, answers, decisions, explanations, catalog)
