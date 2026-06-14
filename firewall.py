"""
firewall.py — The per-step control loop.

observe -> detect -> decide (reversible?) -> act (invalidate + re-anchor, or escalate).
Bounded retries + circuit breaker. Only reversible (no-side-effect) steps are auto-corrected.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Optional

from context import SharedContext
from detectors import DetectorCascade, Violation


@dataclass
class StepResult:
    output: str
    # External, committed effects (emails sent, DB writes, effectful API calls).
    # Empty == reversible.
    side_effects: list[str] = field(default_factory=list)


def is_reversible(step: StepResult) -> bool:
    """Reversible == no committed external side effects (read-only / pure reasoning)."""
    return len(step.side_effects) == 0


@dataclass
class CorrectionOutcome:
    key: str
    status: str  # "passed" | "corrected" | "escalated"
    attempts: int
    final_output: Optional[str]
    violation: Optional[Violation] = None


# An Agent reads from context + a goal and returns a StepResult.
Agent = Callable[[SharedContext, str], StepResult]


class DriftFirewall:
    def __init__(self, ctx: SharedContext, detector: DetectorCascade,
                 max_retries: int = 2) -> None:
        self.ctx = ctx
        self.detector = detector
        self.max_retries = max_retries

    def run_step(self, key: str, agent: Agent, goal: str, reanchor_goal: str,
                 producer: str, provenance: Optional[list[str]] = None) -> CorrectionOutcome:
        attempts = 0
        current_goal = goal
        last_violation: Optional[Violation] = None

        while attempts <= self.max_retries:
            attempts += 1
            step = agent(self.ctx, current_goal)
            result = self.detector.detect(step.output)

            if result.ok:
                self.ctx.write(key, step.output, producer, provenance)
                status = "passed" if attempts == 1 else "corrected"
                return CorrectionOutcome(key, status, attempts, step.output)

            # Violation: record the bad output, then quarantine it.
            last_violation = result.violation
            self.ctx.write(key, step.output, producer, provenance)
            self.ctx.invalidate(key, f"{result.violation.rule}: {result.violation.detail}")

            # Safety gate: never auto-correct an irreversible step.
            if not is_reversible(step):
                return CorrectionOutcome(key, "escalated", attempts, None, last_violation)

            # Reversible -> re-anchor with a stricter goal and retry.
            current_goal = reanchor_goal

        # Circuit breaker tripped.
        return CorrectionOutcome(key, "escalated", attempts, None, last_violation)
