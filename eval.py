"""
eval.py — Produces the one number for the pitch:
baseline vs guarded invariant-violation rate over N runs.
"""
from __future__ import annotations
import random

from pipeline import run_baseline, run_guarded


def run_eval(n: int = 50, drift_prob: float = 0.7, seed: int = 42) -> None:
    random.seed(seed)
    base = sum(run_baseline(drift_prob)["violation"] for _ in range(n))

    random.seed(seed)  # same drift draws -> apples to apples
    guarded = sum(run_guarded(drift_prob)["violation"] for _ in range(n))

    print(f"Runs: {n} | drift probability: {drift_prob:.0%}")
    print(f"Baseline (no ContextGuard): {base:>3}/{n} violated = {base / n:.0%}")
    print(f"Guarded  (ContextGuard):    {guarded:>3}/{n} violated = {guarded / n:.0%}")
    delta = (base - guarded) / n
    print(f"Reduction in invariant violations: {delta:.0%}")


if __name__ == "__main__":
    run_eval()
