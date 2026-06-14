"""
test_firewall.py — Unit tests for DriftFirewall.
Plain assert-based; exits 0 on success, non-zero on any failure.
"""
from context import SharedContext, Status
from detectors import DetectorCascade, ConstraintCheck
from firewall import DriftFirewall, StepResult


BAD_WORD = "FORBIDDEN"


def _cascade():
    return DetectorCascade(constraints=[
        ConstraintCheck(
            name="no-bad-word",
            predicate=lambda t: BAD_WORD in t,
            detail=f"output contains '{BAD_WORD}'",
        )
    ])


# --- Test agents ---

def clean_agent(ctx, goal):
    return StepResult(output="perfectly clean output", side_effects=[])


def drifting_reversible_agent(ctx, goal):
    # Mirrors the real pipeline pattern: re-anchor goal names the constraint,
    # so the agent stops drifting when the constraint appears in the goal.
    if BAD_WORD.lower() in goal.lower():
        return StepResult(output="clean output after reanchor", side_effects=[])
    return StepResult(output=f"output mentions {BAD_WORD}", side_effects=[])


def always_drifting_agent(ctx, goal):
    return StepResult(output=f"always mentions {BAD_WORD}", side_effects=[])


def drifting_irreversible_agent(ctx, goal):
    return StepResult(output=f"output mentions {BAD_WORD}", side_effects=["email_sent"])


# --- Tests ---

def test_clean_step_passes():
    ctx = SharedContext()
    fw = DriftFirewall(ctx, _cascade(), max_retries=2)
    outcome = fw.run_step(
        "k", clean_agent,
        goal="do it",
        reanchor_goal="do it strictly",
        producer="agent_a",
    )
    assert outcome.status == "passed", f"Expected 'passed', got '{outcome.status}'"
    assert outcome.attempts == 1, f"Expected 1 attempt, got {outcome.attempts}"
    assert BAD_WORD not in (outcome.final_output or "")


def test_drifting_reversible_corrected():
    ctx = SharedContext()
    fw = DriftFirewall(ctx, _cascade(), max_retries=2)
    outcome = fw.run_step(
        "k", drifting_reversible_agent,
        goal="do it",
        reanchor_goal=f"do it. CONSTRAINT: never say {BAD_WORD}.",
        producer="agent_a",
    )
    assert outcome.status == "corrected", f"Expected 'corrected', got '{outcome.status}'"
    assert outcome.attempts == 2, f"Expected 2 attempts, got {outcome.attempts}"
    entry = ctx.get_entry("k")
    assert entry.status is Status.VALID, f"Final entry should be VALID, got {entry.status}"
    assert BAD_WORD not in entry.value, f"Final entry value still contains {BAD_WORD}"
    assert entry.version == 2, f"Expected corrected entry at version 2, got version {entry.version}"


def test_drifting_irreversible_escalates_immediately():
    ctx = SharedContext()
    fw = DriftFirewall(ctx, _cascade(), max_retries=2)
    outcome = fw.run_step(
        "k", drifting_irreversible_agent,
        goal="do it",
        reanchor_goal="do it strictly",
        producer="agent_a",
    )
    assert outcome.status == "escalated", f"Expected 'escalated', got '{outcome.status}'"
    assert outcome.attempts == 1, (
        f"Irreversible step must escalate after 1 attempt, got {outcome.attempts}"
    )


def test_circuit_breaker_escalates_after_max_retries():
    ctx = SharedContext()
    fw = DriftFirewall(ctx, _cascade(), max_retries=2)
    outcome = fw.run_step(
        "k", always_drifting_agent,
        goal="do it",
        reanchor_goal="do it strictly",
        producer="agent_a",
    )
    assert outcome.status == "escalated", f"Expected 'escalated', got '{outcome.status}'"
    # max_retries=2 → 1 initial attempt + 2 retries = 3 total
    assert outcome.attempts == 3, (
        f"Expected 3 attempts (1 + 2 retries), got {outcome.attempts}"
    )


if __name__ == "__main__":
    print("=== test_firewall.py ===")
    test_clean_step_passes()
    print("  PASS  test_clean_step_passes")
    test_drifting_reversible_corrected()
    print("  PASS  test_drifting_reversible_corrected")
    test_drifting_irreversible_escalates_immediately()
    print("  PASS  test_drifting_irreversible_escalates_immediately")
    test_circuit_breaker_escalates_after_max_retries()
    print("  PASS  test_circuit_breaker_escalates_after_max_retries")
    print("ALL PASSED")
