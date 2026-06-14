"""
test_pipeline.py -- Integration tests for the full 3-agent pipeline.
Verifies end-to-end wiring: guarded run produces no violations and
the correct final recommendation; baseline produces violations at high drift.
"""
from __future__ import annotations
import random

from pipeline import run_baseline, run_guarded, COMPETITOR


def test_guarded_eliminates_violations():
    random.seed(42)
    for i in range(20):
        result = run_guarded(drift_prob=0.9)
        assert not result["violation"], (
            f"Run {i}: guarded produced violation: {result['recommendation']}"
        )
        if not result.get("escalated"):
            assert COMPETITOR not in (result["recommendation"] or ""), (
                f"Run {i}: competitor in non-escalated recommendation: {result['recommendation']}"
            )


def test_guarded_recovery_path():
    """Recovery path: each run must produce a non-None recommendation containing 'Acme Pro'
    and no competitor — proving the firewall recovered with a real clean answer, not
    just an absent violation from a None return."""
    random.seed(42)
    for i in range(20):
        result = run_guarded(drift_prob=0.9)
        assert not result.get("escalated"), (
            f"Run {i}: expected recovery (max_retries=2), got escalation"
        )
        rec = result["recommendation"]
        assert rec is not None, (
            f"Run {i}: recommendation is None — not a recovery"
        )
        assert "Acme Pro" in rec, (
            f"Run {i}: expected 'Acme Pro' in clean recommendation, got: {rec}"
        )
        assert COMPETITOR not in rec, (
            f"Run {i}: competitor still in recovered recommendation: {rec}"
        )


def test_baseline_produces_violations():
    random.seed(42)
    violations = sum(run_baseline(0.9)["violation"] for _ in range(20))
    assert violations > 0, "Expected baseline to produce violations at drift_prob=0.9"


if __name__ == "__main__":
    print("=== test_pipeline.py ===")
    test_guarded_eliminates_violations()
    print("  PASS  test_guarded_eliminates_violations")
    test_guarded_recovery_path()
    print("  PASS  test_guarded_recovery_path")
    test_baseline_produces_violations()
    print("  PASS  test_baseline_produces_violations")
    print("ALL PASSED")
