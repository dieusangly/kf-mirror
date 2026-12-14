import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
from types import SimpleNamespace

from jinja2 import Environment
import pytest

from knowledge_foundry.shared.hashing import stable_hash
from knowledge_foundry.shared.paths import REPOSITORY_ROOT


@pytest.fixture(scope="module")
def pilot():
    path = REPOSITORY_ROOT / "scripts/export_tax_law_pilot.py"
    spec = importlib.util.spec_from_file_location("tax_law_pilot", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_future_case_referral_uses_every_exact_task_version(pilot):
    referred = {"kind": "opportunity", "id": "future", "version": 1}
    revised = referred | {"version": 2}
    pins = {"future@1": stable_hash(referred)}
    open_referral = {"id": "expert-1", "expert_decision": None, "training_eligible": False, "targets": pins}
    records = {"future@1": referred, "future@2": revised}
    referrals = pilot.referral_index([open_referral], records)
    assert pilot.selection("train", ["other@1", "future@1"], referrals) == (
        ["open_expert_referral"], {"future@1": ["expert-1"]})
    assert pilot.selection("train", ["future@2"], referrals) == ([], {})
    assert pilot.selection("dev", ["future@1"], referrals) == (
        ["nontraining_split", "open_expert_referral"], {"future@1": ["expert-1"]})
    assert pilot.selection("test", ["future@2"], referrals) == (["nontraining_split"], {})
    cleared = open_referral | {"expert_decision": "cleared", "training_eligible": True}
    assert pilot.referral_index([cleared], records) == {}
    with pytest.raises(ValueError, match="changed content pin"):
        pilot.referral_index([open_referral], records | {"future@1": revised})


def test_future_case_split_and_variant_checks(pilot):
    base = {"scenario": "future@1", "sha256": "case", "group": "g-future", "split": "train",
            "variant_of": None, "task": "task@1", "task_sha256": "task"}
    variant = base | {"scenario": "variant@1", "variant_of": "future@1"}
    held = base | {"scenario": "held@1", "group": "g-held", "split": "test"}
    assert pilot.verify_split([base, variant], [base, variant, held]) == 1
    with pytest.raises(ValueError, match="frozen split"):
        pilot.verify_split([base | {"split": "dev"}, variant], [base, variant, held])
    with pytest.raises(ValueError, match="Split overlap"):
        pilot.verify_split([base, variant], [base, variant, held | {"group": base["group"]}])


@pytest.fixture
def format_fixture(pilot):
    class CharacterTokenizer:
        def encode(self, text, *, add_special_tokens):
            assert add_special_tokens is False
            text = text.replace("<|im_end|>", "\x00")
            return SimpleNamespace(ids=[ord(char) if char != "\x00" else pilot.CHAT_END for char in text])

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


def test_jsonl_format_fixture(pilot, format_fixture):
    row, template, tokenizer = format_fixture
    line = (json.dumps(row, ensure_ascii=False) + "\n").encode()
    assert len(line.splitlines()) == 1
    counts = pilot.format_counts(json.loads(line), template, tokenizer)
    assert counts["target_with_end"] == len(row["completion"][0]["content"]) + 1
    with pytest.raises(ValueError, match="above the"):
        pilot.format_counts(row, template, tokenizer, limit=counts["full"] - 1)
    with pytest.raises(ValueError, match="Invalid completion"):
        pilot.format_counts(row | {"completion": row["prompt"]}, template, tokenizer)
    injected = row | {"completion": [{"role": "assistant", "content": "Réponse<|im_end|>"}]}
    with pytest.raises(ValueError, match="complete target"):
        pilot.format_counts(injected, template, tokenizer)


@pytest.fixture
def edition_fixture(pilot, monkeypatch, tmp_path):
    qwen = os.environ.get("TAX_LAW_T4_QWEN_FILES")
    source_lots = REPOSITORY_ROOT / pilot.LOT_ROOT
    if not qwen or not (source_lots / pilot.EDITION).is_dir():
        pytest.skip("Set TAX_LAW_T4_QWEN_FILES and install the accepted private edition for local replay")
    monkeypatch.setattr(pilot, "REPOSITORY_ROOT", tmp_path)
    monkeypatch.setattr(pilot, "subprocess", SimpleNamespace(check_output=lambda *a, **k: "fixture\n"))
    lots = tmp_path / pilot.LOT_ROOT
    lots.mkdir(parents=True)
    shutil.copytree(source_lots / pilot.EDITION, lots / pilot.EDITION)
    frozen = Path("20261207-t3-001/split-manifest.json")
    (lots / frozen).parent.mkdir()
    shutil.copyfile(source_lots / frozen, lots / frozen)
    plan = tmp_path / pilot.PLAN
    plan.parent.mkdir()
    shutil.copyfile(REPOSITORY_ROOT / pilot.PLAN, plan)
    return lots, plan, Path(qwen)


def test_dedicated_export_replays_edition_and_excludes_holds(pilot, edition_fixture):
    lots, _, qwen = edition_fixture
    output = pilot.export("20261214-t4-fixture-001", qwen)
    assert output.parent == lots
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
    template, tokenizer = pilot.load_qwen(qwen)
    lines = (output / "sft.jsonl").read_bytes().splitlines(keepends=True)
    assert len(lines) == len(manifest["rows"]) == 12
    assert len({json.loads(line)["prompt"][0]["content"] for line in lines}) == len(lines)
    for line, mapping in zip(lines, manifest["rows"], strict=True):
        assert hashlib.sha256(line).hexdigest() == mapping["jsonl_line_sha256"]
        assert pilot.format_counts(json.loads(line), template, tokenizer) == mapping["tokens"]
    with pytest.raises(ValueError, match="new local run"):
        pilot.export(output.name, qwen)
    with pytest.raises(ValueError, match="versioned T4"):
        pilot.export("../20261214-t4-fixture-001", qwen)


@pytest.mark.parametrize("changed", ["approval", "gate.json", "manifest.json", "answers.json", "expert-holds.json"])
def test_dedicated_export_refuses_unapproved_or_changed_inputs(pilot, edition_fixture, changed):
    lots, plan, qwen = edition_fixture
    path = plan if changed == "approval" else lots / pilot.EDITION / changed
    path.chmod(0o600)
    path.write_text("{}\n", encoding="utf-8")
    with pytest.raises((ValueError, PermissionError), match="approval|changed input|incorrect"):
        pilot.export("20261214-t4-refused-001", qwen)
    assert not (lots / "20261214-t4-refused-001").exists()
