"""Dispatch a declared operation only under its registered semantics."""
from dataclasses import dataclass
from typing import Callable, Mapping


@dataclass(frozen=True)
class Verifier:
    version: str
    check: Callable[[Mapping], tuple[bool, str]]


def verify(operation, semantics, inputs, backends):
    backend = backends.get((operation, semantics))
    if backend is None:
        return {"outcome": "unsupported_by_verifier", "verifier": "unsupported",
                "reason": f"No registered checker for {operation} under {semantics}."}
    valid, reason = backend.check(inputs)
    if type(valid) is not bool:
        raise ValueError("checker did not return a boolean decision")
    return {"outcome": "valid" if valid else "invalid", "verifier": backend.version, "reason": reason}


def checked_symbolic(inputs):
    """Optional adapter for a complete encoding under the frozen engine's own semantics."""
    from knowledge_foundry.reasoning_engine.runtime import execute

    if inputs["config"]["semantics"] != "candidate-conflict-then-usable-closure-1":
        raise ValueError("incompatible engine semantics")
    _, certificate = execute(inputs["encoding"], inputs["query"], inputs["config"])
    return certificate["valid"], "Certificate check for the supplied encoding and query."
