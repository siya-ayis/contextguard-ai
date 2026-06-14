"""
detectors.py — Layered detector cascade.

Cheap deterministic checks run first (schema, constraints, policy). The semantic
layer (an LLM / Foundry evaluator) is a stub that only fires on ambiguity. This is
why ContextGuard is not "just an LLM judge": most violations never reach layer 2.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass
class Violation:
    rule: str
    detail: str
    severity: str = "high"


@dataclass
class DetectionResult:
    ok: bool
    violation: Optional[Violation] = None
    layer: str = ""


class ConstraintCheck:
    """Layer 1: deterministic. predicate(text) -> True means VIOLATED."""

    def __init__(self, name: str, predicate: Callable[[str], bool], detail: str) -> None:
        self.name = name
        self.predicate = predicate
        self.detail = detail

    def run(self, text: str) -> Optional[Violation]:
        return Violation(self.name, self.detail) if self.predicate(text) else None


class SemanticCheck:
    """Layer 2: stub for an LLM / Foundry evaluator. Swap `judge` for a real call."""

    def __init__(self, judge: Optional[Callable[[str], Optional[Violation]]] = None) -> None:
        self.judge = judge

    def run(self, text: str) -> Optional[Violation]:
        return self.judge(text) if self.judge else None


class DetectorCascade:
    def __init__(self, constraints: list[ConstraintCheck],
                 semantic: Optional[SemanticCheck] = None) -> None:
        self.constraints = constraints
        self.semantic = semantic

    def detect(self, text: str) -> DetectionResult:
        # Layer 1 — cheap, deterministic, always runs.
        for check in self.constraints:
            v = check.run(text)
            if v:
                return DetectionResult(ok=False, violation=v, layer="deterministic")
        # Layer 2 — only on escalation.
        if self.semantic:
            v = self.semantic.run(text)
            if v:
                return DetectionResult(ok=False, violation=v, layer="semantic")
        return DetectionResult(ok=True, layer="deterministic")
