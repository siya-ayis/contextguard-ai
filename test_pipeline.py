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


def test_guarded_clean_recommendation():
    random.seed(42)
    result = run_guarded(drift_prob=0.9)
    assert not result.get("escalated"), "Expected recovery, got escalation"
    assert "Acme Pro" in (result["recommendation"] or ""), (
        f"Expected 'Acme Pro' in recommendation, got: {result['recommendation']}"
    )


def test_baseline_produces_violations():
    random.seed(42)
    violations = sum(run_baseline(0.9)["violation"] for _ in range(20))
    assert violations > 0, "Expected baseline to produce violations at drift_prob=0.9"


if __name__ == "__main__":
    print("=== test_pipeline.py ===")
    test_guarded_eliminates_violations()
    print("  PASS  test_guarded_eliminates_violations")
    test_guarded_clean_recommendation()
    print("  PASS  test_guarded_clean_recommendation")
    test_baseline_produces_violations()
    print("  PASS  test_baseline_produces_violations")
    print("ALL PASSED")
