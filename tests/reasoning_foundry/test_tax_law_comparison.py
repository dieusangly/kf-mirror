from contextlib import contextmanager
import json
from types import SimpleNamespace

import pytest

from knowledge_foundry.shared.hashing import stable_hash
from knowledge_foundry.shared.paths import REPOSITORY_ROOT


@pytest.fixture
def comparison(monkeypatch):
    monkeypatch.syspath_prepend(str(REPOSITORY_ROOT / "scripts"))
    import compare_tax_law_pilot

    return compare_tax_law_pilot


def test_paired_generation_uses_the_same_tokens_and_resumes(comparison, monkeypatch, tmp_path):
    calls = []

    @contextmanager
    def server(*args):
        def request(endpoint, body):
            assert endpoint == "completion"
            calls.append(body)
            if len(calls) == 2:
                raise TimeoutError("interrupted")
            return {
                "content": "réponse", "tokens": [31], "stop_type": "eos",
                "tokens_evaluated": len(body["prompt"]), "truncated": False,
                "generation_settings": {"lora": body["lora"]},
                "timings": {"prompt_ms": 1, "predicted_ms": 1},
            }

        yield request, 0

    monkeypatch.setattr(comparison, "local_server", server)
    args = SimpleNamespace(llama_server=None, model=None, lora=None, threads=1, max_new_tokens=2048)
    inputs = {"test": "blind facts and question"}
    tokens = {"test": [17, 18]}
    with pytest.raises(TimeoutError):
        comparison.run_generation(args, tmp_path, inputs, tokens, {})
    assert len(list((tmp_path / "responses").glob("*.json"))) == 1
    comparison.run_generation(args, tmp_path, inputs, tokens, {})
    assert len(calls) == 3
    assert calls[1] == calls[2]
    assert {call["lora"][0]["scale"] for call in calls} == {0.0, 1.0}
    for call in calls:
        assert call["prompt"] == tokens["test"]
        assert call["n_predict"] == 2048
        assert call["cache_prompt"] is False
    candidates = json.loads((tmp_path / "candidates.json").read_bytes())
    assert candidates[0].keys() == {"case", "prompt", "responses"}
    assert list(candidates[0]["responses"].values()) == ["réponse", "réponse"]


def test_comparison_requires_complete_blinded_grades(comparison, monkeypatch, tmp_path):
    prompts = {"test": "blind facts and question"}
    lineage = {"test": {"group": "g1", "topic": "topic", "level": "moyen"}}
    monkeypatch.setattr(comparison, "load_dossiers", lambda: (prompts, lineage))
    key = {"test": {"a": "t5", "b": "base"}}
    candidates = [{"case": "test", "prompt": prompts["test"], "responses": {"a": "A", "b": "B"}}]
    comparison.write_json(tmp_path / "manifest.json", {"model_key_sha256": stable_hash(key)})
    comparison.write_json(tmp_path / "model-key.json", key)
    comparison.write_json(tmp_path / "candidates.json", candidates)
    (tmp_path / "responses").mkdir()
    for label, answer in candidates[0]["responses"].items():
        comparison.write_json(tmp_path / "responses" / f"{label}.json", {
            "answer": answer, "case": "test", "stop": "eos",
        })
    grade_path = tmp_path / "grades.json"
    grades = {
        "reviewer": "test reviewer", "candidates_sha256": stable_hash(candidates),
        "grades": {
            "a": dict(criteria=dict.fromkeys(comparison.CRITERIA, 1), notes="All supported", critical_error=None),
            "b": dict(criteria=dict.fromkeys(comparison.CRITERIA, 0), notes="Unsupported", critical_error="Wrong edition"),
        },
    }
    comparison.write_json(grade_path, grades | {"grades": {"a": grades["grades"]["a"]}})
    with pytest.raises(ValueError, match="every blinded candidate"):
        comparison.compare(tmp_path, grade_path)
    comparison.write_json(grade_path, grades)
    comparison.compare(tmp_path, grade_path)
    report = json.loads((tmp_path / "comparison.json").read_bytes())
    assert report["overall"]["delta_t5_minus_base"] == 4
    assert report["full_passes"] == {"base": 0, "t5": 1}
    assert report["critical_errors"] == {"base": 1, "t5": 0}
