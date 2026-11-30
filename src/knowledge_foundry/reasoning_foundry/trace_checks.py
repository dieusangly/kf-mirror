"""Partial checks on evidence-bound claims and impact selection for versioned traces."""
from datetime import date
from fractions import Fraction
from math import prod

from .contracts import closure


def arithmetic(operation, operands, claim):
    """Check an explicit numeric proposition. Rounded percentages use the displayed precision."""
    values = [Fraction(str(value)) for value in operands]
    if operation in {"ratio", "strict"}:
        if len(values) != (3 if operation == "strict" else 2) or values[1] <= 0:
            raise ValueError("expected a positive denominator and an explicit threshold for strict")
        value = 100 * values[0] / values[1]
        if operation == "strict":
            return type(claim) is bool and (value > values[2]) == claim
        precision = len(str(claim).partition(".")[2])
        expected = Fraction(str(claim))
        return round(value, precision) == expected if precision else value == expected
    if operation == "produit" and values:
        value = prod(values)
    elif operation == "somme" and values:
        value = sum(values)
    elif operation == "difference" and len(values) == 2:
        value = values[0] - values[1]
    else:
        raise ValueError("unsupported arithmetic expression")
    return value == Fraction(str(claim))


def chronology(left, right, relation):
    first, second = date.fromisoformat(left), date.fromisoformat(right)
    return {"avant": first < second, "après": first > second, "même jour": first == second}[relation]


def check_claim(operation, inputs):
    """Use only the declared semantics. Edition and unique-locator diagnostics come from the binder."""
    if operation == "calcul":
        ok = arithmetic(*inputs)
    elif operation == "chronologie":
        ok = chronology(*inputs)
    elif operation == "dependances":
        facts, preceding, cited_facts, prerequisites = inputs
        ok = set(cited_facts) <= set(facts) and set(prerequisites) <= set(preceding)
    elif operation == "localisation":
        allowed, located, errors = inputs
        if errors or not set(located) <= set(allowed):
            return "insufficient_support"
        return "valid" if located else "not_applicable"
    else:
        return "unsupported_by_verifier"
    return "valid" if ok else "invalid"


def descendants(steps, root):
    edges = {s["id"]: [] for s in steps}
    for step in steps:
        for parent in step["depends_on"]:
            edges[parent].append(step["id"])
    return sorted(closure([root], edges) - {root})


def select_revalidation(dependencies, changed):
    """Select exact trajectory versions by changed input or backend pin, or by trajectory itself."""
    changed = set(changed)
    known = set(dependencies).union(*(set(items) for items in dependencies.values()))
    if not changed or changed - known:
        raise ValueError(f"empty or unknown impact selection: {sorted(changed - known)}")
    return sorted(k for k, deps in dependencies.items() if k in changed or changed.intersection(deps))


def revalidate_selected(current, dependencies, changed, evaluate, reason):
    """Return a new current view and immutable revisions for the selected trajectory versions.

    The caller authenticates inputs and supplies the projection for each selected trajectory.
    Changed coverage needs an explicit inventory decision. No omission withdraws a judgment.
    """
    if not reason.strip():
        raise ValueError("a revalidation reason is required")
    selected = select_revalidation(dependencies, changed)
    prior = {row["id"]: row for row in current}
    if len(prior) != len(current):
        raise ValueError("provide one current version per judgment")
    result = dict(prior)
    revisions = []
    metadata = {"version", "supersedes", "change_reason"}
    for key in selected:
        candidates = list(evaluate(key))
        expected = {i for i, row in prior.items() if row["trajectory"] == key}
        if (not expected or len(candidates) != len(expected) or
                {r["id"] for r in candidates} != expected or any(r["trajectory"] != key for r in candidates)):
            raise ValueError(f"judgment coverage changed for {key}")
        for row in candidates:
            old = prior[row["id"]]
            content = {k: v for k, v in row.items() if k not in metadata}
            if content == {k: v for k, v in old.items() if k not in metadata}:
                continue
            revision = dict(content, version=old["version"] + 1,
                            supersedes=f'{old["id"]}@{old["version"]}', change_reason=reason)
            revisions.append(revision)
            result[old["id"]] = revision
    return list(result.values()), revisions
