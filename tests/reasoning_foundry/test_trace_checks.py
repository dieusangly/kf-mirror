import pytest

from knowledge_foundry.reasoning_foundry.trace_checks import (
    arithmetic, check_claim, descendants, revalidate_selected, select_revalidation,
)


def test_percentage_precision_and_strict_boundary():
    assert arithmetic("ratio", [320, 1100], "29.09")
    assert not arithmetic("ratio", [249, 1000], 25)
    assert arithmetic("strict", [250, 1000, 25], False)
    assert arithmetic("strict", [251, 1000, 25], True)
    with pytest.raises(ValueError):
        arithmetic("ratio", [0, 0], 0)


def test_missing_evidence_and_unknown_semantics():
    assert check_claim("localisation", [["s@1"], [], []]) == "not_applicable"
    assert check_claim("localisation", [["s@1"], [], ["ambiguous"]]) == "insufficient_support"
    assert check_claim("legal-sufficiency", []) == "unsupported_by_verifier"


def test_dependency_fanout_and_unrelated_branches():
    steps = [{"id":name, "depends_on":parents} for name, parents in
             [("a", []), ("b", []), ("c", ["a"]), ("d", ["b", "c"])]]
    assert descendants(steps, "a") == ["c", "d"]
    assert select_revalidation({"t@1": ["r@1"], "u@1": ["r@2"]}, ["r@1"]) == ["t@1"]


def test_partial_or_cross_trace_rescore_cannot_replace_prior_judgments():
    prior = [{"id":"j","trajectory":"t@1","version":1}]
    deps = {"t@1":["c@1"]}
    for candidates in ([], [dict(prior[0], trajectory="u@1")], prior * 2):
        with pytest.raises(ValueError, match="coverage"):
            revalidate_selected(prior, deps, ["c@1"], lambda _: candidates, "new checker")
    assert prior == [{"id":"j","trajectory":"t@1","version":1}]
