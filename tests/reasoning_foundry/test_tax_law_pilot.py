import hashlib
import json
import os
from pathlib import Path
import shutil
from types import SimpleNamespace

from jinja2 import Environment
import pytest

from knowledge_foundry.shared.hashing import stable_hash
from knowledge_foundry.shared.paths import REPOSITORY_ROOT
from scripts.training.replay_plan import replay_plan


@pytest.fixture(scope="module")
def dataset():
    from scripts.training import export_tax_law_dataset
    return export_tax_law_dataset


def test_pilot_2_frozen_exporter(dataset):
    # The archived inputs.sha256 checks the file at this exact path before import.
    path = REPOSITORY_ROOT / "scripts/export_tax_law_dataset.py"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "9ffc7c01094ad941d8db9bb6427ce37e2744d3629eb47d4c8a87abe2a1238701"
    assert Path(dataset.__file__).resolve() == path


def test_pilot_2_replay_record(dataset, tmp_path):
    with replay_plan(2, directory=tmp_path) as path:
        record = path.read_text(encoding="utf-8")
    assert not path.exists()
    assert dataset.QWEN in record
    assert dataset.QWEN_REVISION in record
    confirmation, = (p for p in record.split("\n\n") if p.startswith("**Owner confirmation, 17 December 2026.**"))
    assert hashlib.sha256(confirmation.encode()).hexdigest() == "78a699f5fb50abe6401db22f4139bdb43df53bce3e64476165e9d9a247b2c49f"


@pytest.mark.parametrize("pilot,following,digest", [
    (3, "T1", "1af7a85120c25784e8fa8b6a3739a225db6cbdee4ae1c2f137a7211795defbb7"),
    (4, "Dataset", "5184d6d8077ef555952e486ff2fb0585135981a0fe4de64d8dc59145638796c7"),
])
def test_frozen_rights_sections(pilot, following, digest, tmp_path):
    with replay_plan(pilot, directory=tmp_path) as path:
        assert path.name == f"tax-law-pilot-{pilot}-training-plan.md"
        body = path.read_text().split("## Rights confirmation\n")[1].split(f"## {following}")[0].strip()
        assert hashlib.sha256(body.encode()).hexdigest() == digest


def test_replay_plan_cleanup_and_collision(dataset, tmp_path):
    path = tmp_path / dataset.PLAN.name
    with pytest.raises(RuntimeError, match="replay failed"):
        with replay_plan(1, directory=tmp_path):
            dataset.verify_owner_approval(path.read_text())
            raise RuntimeError("replay failed")
    assert not path.exists()
    path.write_text("existing record")
    with pytest.raises(FileExistsError):
        with replay_plan(1, directory=tmp_path):
            pytest.fail("overwrote an existing record")
    assert path.read_text() == "existing record"


def test_future_case_referral_uses_every_exact_task_version(dataset):
    referred = {"kind": "opportunity", "id": "future", "version": 1}
    revised = referred | {"version": 2}
    pins = {"future@1": stable_hash(referred)}
    open_referral = {"id": "expert-1", "expert_decision": None, "training_eligible": False, "targets": pins}
    records = {"future@1": referred, "future@2": revised}
    referrals = dataset.referral_index([open_referral], records)
    assert dataset.selection("train", ["other@1", "future@1"], referrals) == (
        ["open_expert_referral"], {"future@1": ["expert-1"]})
    assert dataset.selection("train", ["future@2"], referrals) == ([], {})
    assert dataset.selection("dev", ["future@1"], referrals) == (
        ["nontraining_split", "open_expert_referral"], {"future@1": ["expert-1"]})
    assert dataset.selection("test", ["future@2"], referrals) == (["nontraining_split"], {})
    cleared = open_referral | {"expert_decision": "cleared", "training_eligible": True}
    assert dataset.referral_index([cleared], records) == {}
    with pytest.raises(ValueError, match="changed content pin"):
        dataset.referral_index([open_referral], records | {"future@1": revised})


def test_future_case_split_and_variant_checks(dataset):
    base = {"scenario": "future@1", "sha256": "case", "group": "g-future", "split": "train",
            "variant_of": None, "task": "task@1", "task_sha256": "task"}
    variant = base | {"scenario": "variant@1", "variant_of": "future@1"}
    held = base | {"scenario": "held@1", "group": "g-held", "split": "test"}
    assert dataset.verify_split([base, variant], [base, variant, held]) == 1
    with pytest.raises(ValueError, match="frozen split"):
        dataset.verify_split([base | {"split": "dev"}, variant], [base, variant, held])
    with pytest.raises(ValueError, match="Split overlap"):
        dataset.verify_split([base, variant], [base, variant, held | {"group": base["group"]}])


@pytest.fixture
def format_fixture(dataset):
    class CharacterTokenizer:
        def encode(self, text, *, add_special_tokens):
            assert add_special_tokens is False
            text = text.replace("<|im_end|>", "\x00")
            return SimpleNamespace(ids=[ord(char) if char != "\x00" else dataset.CHAT_END for char in text])

        def decode(self, ids, *, skip_special_tokens):
            assert skip_special_tokens is False
            return "".join(chr(i) for i in ids)

    template = Environment().from_string(
        "{% for m in messages %}{{ m.role }}\n{{ m.content }}<|im_end|>\n{% endfor %}"
        "{% if add_generation_prompt and not enable_thinking %}assistant\n{% endif %}"
    )
    row = {"prompt": [{"role": "user", "content": "Fait [F1]."}],
           "completion": [{"role": "assistant", "content": "Réponse [F1].\nExplication."}]}
    return row, template, CharacterTokenizer()


def test_jsonl_format_fixture(dataset, format_fixture):
    row, template, tokenizer = format_fixture
    line = (json.dumps(row, ensure_ascii=False) + "\n").encode()
    assert len(line.splitlines()) == 1
    counts = dataset.format_counts(json.loads(line), template, tokenizer)
    assert counts["target_with_end"] == len(row["completion"][0]["content"]) + 1
    with pytest.raises(ValueError, match="above the"):
        dataset.format_counts(row, template, tokenizer, limit=counts["full"] - 1)
    with pytest.raises(ValueError, match="Invalid completion"):
        dataset.format_counts(row | {"completion": row["prompt"]}, template, tokenizer)
    injected = row | {"completion": [{"role": "assistant", "content": "Réponse<|im_end|>"}]}
    with pytest.raises(ValueError, match="complete target"):
        dataset.format_counts(injected, template, tokenizer)


@pytest.fixture
def edition_fixture(dataset, monkeypatch, tmp_path):
    qwen = os.environ.get("TAX_LAW_T4_QWEN_FILES")
    source_lots = REPOSITORY_ROOT / dataset.LOT_ROOT
    if not qwen or not (source_lots / dataset.EDITION).is_dir():
        pytest.skip("Set TAX_LAW_T4_QWEN_FILES and install the accepted private edition for local replay")
    monkeypatch.setattr(dataset, "REPOSITORY_ROOT", tmp_path)
    monkeypatch.setattr(dataset, "subprocess", SimpleNamespace(check_output=lambda *a, **k: "fixture\n"))
    lots = tmp_path / dataset.LOT_ROOT
    lots.mkdir(parents=True)
    shutil.copytree(source_lots / dataset.EDITION, lots / dataset.EDITION)
    frozen = Path("20261207-t3-001/split-manifest.json")
    (lots / frozen).parent.mkdir()
    shutil.copyfile(source_lots / frozen, lots / frozen)
    (tmp_path / "doc").mkdir()
    with replay_plan(1, directory=tmp_path / "doc") as plan:
        yield lots, plan, Path(qwen)


def test_dedicated_export_replays_edition_and_excludes_holds(dataset, edition_fixture):
    lots, _, qwen = edition_fixture
    output = lots / "20261214-t4-fixture-001"
    dataset.main(["replay-20261214-t4-export-001", "--run-id", output.name, "--qwen-files", str(qwen)])
    assert output.stat().st_mode & 0o777 == 0o700
    ledger = json.loads((output / "eligibility-ledger.json").read_bytes())
    gate = json.loads((output / "gate.json").read_bytes())
    manifest = json.loads((output / "manifest.json").read_bytes())
    assert gate["gate"] == "accepted"
    assert gate["counts"]["candidates"] == gate["counts"]["examples"] == 12
    assert gate["counts"]["train_open_referral"] == 6
    assert {e["case"] for e in ledger if e["split"] == "train" and e["referrals"]} == {
        "df-02a@1", "df-02b@1", "df-06a@1", "df-06b@1", "df-21a@1", "df-21b@1",
    }
    assert all(e["split"] == "train" and not e["referrals"] for e in ledger if e["eligible"])
    assert all(e["eligible"] or e["reasons"] for e in ledger)
    template, tokenizer = dataset.load_qwen(qwen)
    data = (output / "sft.jsonl").read_bytes()
    assert hashlib.sha256(data).hexdigest() == "f8048b7a8868d977d4acbb94aad2289ed789235bad015a9098941d6d2407590f"
    lines = data.splitlines(keepends=True)
    assert len(lines) == len(manifest["rows"]) == 12
    assert len({json.loads(line)["prompt"][0]["content"] for line in lines}) == len(lines)
    for line, mapping in zip(lines, manifest["rows"], strict=True):
        assert hashlib.sha256(line).hexdigest() == mapping["jsonl_line_sha256"]
        assert dataset.format_counts(json.loads(line), template, tokenizer) == mapping["tokens"]
    with pytest.raises(ValueError, match="new local run"):
        dataset.replay_20261214_t4_export_001(output.name, qwen)
    with pytest.raises(ValueError, match="versioned T4"):
        dataset.replay_20261214_t4_export_001("../20261214-t4-fixture-001", qwen)


@pytest.mark.parametrize("changed", ["approval", "gate.json", "manifest.json", "answers.json", "expert-holds.json"])
def test_dedicated_export_refuses_unapproved_or_changed_inputs(dataset, edition_fixture, changed):
    lots, plan, qwen = edition_fixture
    path = plan if changed == "approval" else lots / dataset.EDITION / changed
    path.chmod(0o600)
    path.write_text("{}\n", encoding="utf-8")
    with pytest.raises((ValueError, PermissionError), match="approval|changed input|incorrect"):
        dataset.replay_20261214_t4_export_001("20261214-t4-refused-001", qwen)
    assert not (lots / "20261214-t4-refused-001").exists()


@pytest.fixture
def qualified_split(dataset, monkeypatch, tmp_path, format_fixture):
    qwen_files = os.environ.get("TAX_LAW_T4_QWEN_FILES")
    if not qwen_files:
        _, template, tokenizer = format_fixture
        monkeypatch.setattr(dataset, "load_qwen", lambda _: (template, tokenizer))
    source = "source@1"
    passage = "passage@1"
    case = {
        "id": "case", "version": 1, "group": "family",
        "input": {"locale": "fr-FR", "scope": "TVA", "assessment_date": "2024-12-31",
                  "task": "Qualifier la dépense.", "sources": [source],
                  "facts": [{"id": "F1", "text": "Livraison en juin.", "origin": "synthetic"}]},
    }
    answer = {"id": "answer", "version": 1, "scenario": "case@1", "passages": [passage],
              "decisions": ["Vérifier la facture."], "findings": [], "alternatives": [], "missing_facts": []}
    explanation = {"id": "explanation", "version": 1, "scenario": "case@1", "reference": "answer@1",
                   "steps": [{"id": "S1", "action": "Vérifier", "output": "La facture est requise.",
                              "facts": ["F1"], "passages": [passage], "depends_on": []}]}
    targets = dataset.pin_records((case, answer, explanation))
    row = {"case": "case@1", "case_sha256": targets["case@1"], "dossier_sha256": dataset.duplicate_key(case),
           "group": "family", "split": "validation", "variant_of": None}
    frozen = {"cases": [row]}
    entry = {
        "case": case, "answer": answer, "explanation": explanation,
        "review": {"decision": "accepted", "independent": True, "targets": targets},
        "rights": {"decision": "cleared", "targets": targets, "evidence_sha256": "a" * 64},
        "open_holds": [], "editions": {source: {"edition": "2024"}},
        "excerpts": {passage: {"source": source, "excerpt": "Texte applicable."}},
        "execution_metadata": "identity-sentinel",
    }

    def run():
        frozen_path = tmp_path / "split.json"
        frozen_bytes = dataset.json_bytes(frozen)
        frozen_path.write_bytes(frozen_bytes)
        packet = {"split": "validation", "frozen_split_sha256": dataset.sha256(frozen_bytes), "cases": [entry]}
        packet_path = tmp_path / "packet.json"
        packet_bytes = dataset.json_bytes(packet)
        packet_path.write_bytes(packet_bytes)
        output = tmp_path / "output"
        dataset.main(["export", "--packet", str(packet_path), "--packet-sha256", dataset.sha256(packet_bytes),
                      "--frozen-split", str(frozen_path), "--qwen-files", qwen_files or str(tmp_path),
                      "--output", str(output)])
        return output

    return run, entry, frozen


def test_split_export_keeps_execution_metadata_out_of_outputs(qualified_split):
    run, _, _ = qualified_split
    output = run()
    assert output.stat().st_mode & 0o777 == 0o700
    assert {file.name for file in output.iterdir()} == {"validation.jsonl", "manifest.json"}
    manifest = json.loads((output / "manifest.json").read_bytes())
    data = (output / "validation.jsonl").read_bytes()
    assert manifest["split"] == "validation"
    assert manifest["files"]["validation.jsonl"] == hashlib.sha256(data).hexdigest()
    assert manifest["rows"][0]["rights_evidence_sha256"] == "a" * 64
    assert set(json.loads(data)) == {"prompt", "completion"}
    assert all(b"identity-sentinel" not in file.read_bytes() for file in output.iterdir())
    with pytest.raises(FileExistsError):
        run()


@pytest.mark.parametrize("problem", ["rights", "review_hold", "overlap"])
def test_split_export_refuses_holds_and_family_overlap(qualified_split, tmp_path, problem):
    run, entry, frozen = qualified_split
    if problem == "rights":
        entry["rights"]["decision"] = "pending"
    elif problem == "review_hold":
        entry["open_holds"] = ["review-pending"]
    else:
        row = frozen["cases"][0]
        frozen["cases"].append(row | {"case": "held@1", "split": "test", "dossier_sha256": "b" * 64})
    with pytest.raises(ValueError, match="Rights clearance|family crosses splits"):
        run()
    assert not (tmp_path / "output").exists()
