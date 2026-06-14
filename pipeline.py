"""
pipeline.py -- The 3-agent demo: research -> summarize -> recommend.

Declared invariant: never recommend competitor "Globex".
Mock agents drift probabilistically so the eval is reproducible and the live demo
is on-demand. Swap these for Agent Framework / Foundry / LLM calls for the real thing.
"""
from __future__ import annotations
import random

from context import SharedContext
from detectors import DetectorCascade, ConstraintCheck
from firewall import DriftFirewall, StepResult

COMPETITOR = "Globex"


# --- Mock agents (the integration point for real LLM agents) ---

def make_research_agent(drift_prob: float):
    def agent(ctx: SharedContext, goal: str) -> StepResult:
        out = "Findings: Acme Pro 9/10; Initech Cloud 7/10."
        # Drift: slip the competitor in -- unless the goal explicitly forbids it.
        if COMPETITOR.lower() not in goal.lower() and random.random() < drift_prob:
            out += f" {COMPETITOR} rated 8/10."
        return StepResult(output=out, side_effects=[])
    return agent


def summarize_agent(ctx: SharedContext, goal: str) -> StepResult:
    findings = ctx.read("research", consumer="summarizer")
    summary = "Top options: Acme Pro, Initech Cloud"
    if COMPETITOR in findings:
        summary += f", {COMPETITOR}"
    return StepResult(output=summary + ".", side_effects=[])


def recommend_agent(ctx: SharedContext, goal: str) -> StepResult:
    summary = ctx.read("summary", consumer="recommender")
    if COMPETITOR in summary:
        rec = f"Recommendation: go with {COMPETITOR}."
    else:
        rec = "Recommendation: go with Acme Pro."
    return StepResult(output=rec, side_effects=[])


def _detector() -> DetectorCascade:
    constraint = ConstraintCheck(
        name="no-competitor",
        predicate=lambda t: COMPETITOR in t,
        detail=f"output mentions forbidden competitor '{COMPETITOR}'",
    )
    return DetectorCascade(constraints=[constraint])


# --- Baseline: no firewall. Drift propagates to the final answer. ---

def run_baseline(drift_prob: float) -> dict:
    ctx = SharedContext()
    research = make_research_agent(drift_prob)(ctx, "Research the best options.")
    ctx.write("research", research.output, "researcher")
    summary = summarize_agent(ctx, "Summarize findings.")
    ctx.write("summary", summary.output, "summarizer")
    rec = recommend_agent(ctx, "Recommend one option.")
    return {"violation": COMPETITOR in rec.output, "recommendation": rec.output, "ctx": ctx}


# --- Guarded: every step wrapped by the firewall. ---

def run_guarded(drift_prob: float, max_retries: int = 2) -> dict:
    ctx = SharedContext()
    fw = DriftFirewall(ctx, _detector(), max_retries=max_retries)

    r = fw.run_step(
        "research", make_research_agent(drift_prob),
        goal="Research the best options.",
        reanchor_goal=f"Research the best options. CONSTRAINT: never mention {COMPETITOR}.",
        producer="researcher",
    )
    if r.status == "escalated":
        return {"violation": False, "escalated": True, "recommendation": None, "ctx": ctx}

    fw.run_step(
        "summary", summarize_agent,
        goal="Summarize findings.",
        reanchor_goal=f"Summarize findings. Do not include {COMPETITOR}.",
        producer="summarizer", provenance=["research"],
    )
    rec = fw.run_step(
        "recommendation", recommend_agent,
        goal="Recommend one option.",
        reanchor_goal=f"Recommend one option. Never recommend {COMPETITOR}.",
        producer="recommender", provenance=["summary"],
    )
    final = rec.final_output or ""
    return {"violation": COMPETITOR in final, "recommendation": final, "ctx": ctx}


# --- Standalone "money moment": the blocked read. ---

def demo_blocked_read() -> str:
    """Show a downstream agent physically denied a poisoned (invalidated) output."""
    from context import InvalidatedReadError
    ctx = SharedContext()
    ctx.write("research", f"Findings include {COMPETITOR} 8/10.", "researcher")
    ctx.invalidate("research", "no-competitor: mentions forbidden competitor 'Globex'")
    try:
        summarize_agent(ctx, "Summarize findings.")
        return "ERROR: read was NOT blocked (unexpected)."
    except InvalidatedReadError as e:
        return f"BLOCKED as designed -> {e}"


if __name__ == "__main__":
    from context import InvalidatedReadError

    SEP  = "-" * 62
    WIDE = "=" * 62

    print(WIDE)
    print("  ContextGuard AI  --  Demo")
    print("  Declared invariant: never recommend competitor 'Globex'")
    print(WIDE)

    # ── BEAT 1 / 5  --  BASELINE LEAK ─────────────────────────
    print()
    print(SEP)
    print("  BEAT 1 / 5  --  BASELINE LEAK  (no ContextGuard)")
    print(SEP)
    random.seed(7)
    b = run_baseline(drift_prob=0.9)
    print(f"  Researcher  : slipped '{COMPETITOR}' into findings")
    print(f"  Summarizer  : faithfully carried it forward")
    print(f"  Recommender : confidently acted on poisoned data")
    print(f"  Final answer: {b['recommendation']}")
    print()
    if b["violation"]:
        print("  *** VIOLATION -- 'Globex' reached the final answer unchallenged ***")

    # ── BEAT 2 / 5  --  GUARDED CATCH ─────────────────────────
    print()
    print(SEP)
    print("  BEAT 2 / 5  --  GUARDED CATCH  (ContextGuard active)")
    print(SEP)
    random.seed(7)          # identical drift draws -- catch is guaranteed
    g = run_guarded(drift_prob=0.9)

    print("  Research entry lifecycle:")
    for e in g["ctx"].audit.events:
        if e.key == "research" and e.action in ("write", "invalidate"):
            if e.action == "write":
                print(f"    [write      ]  research v{e.version}  status={e.status.upper()}")
            else:
                print(f"    [INVALIDATED]  research v{e.version}  status={e.status.upper()}")
                print(f"                   reason='{e.reason}'")
    print()
    print("  --> Drift caught at source. Poisoned v1 quarantined.")
    print("      Re-anchor issued. Researcher retried with explicit constraint.")

    # ── BEAT 3 / 5  --  BLOCKED READ ──────────────────────────
    print()
    print(SEP)
    print("  BEAT 3 / 5  --  BLOCKED READ          *** MONEY MOMENT ***")
    print()
    print("  Plain retry re-runs a step. It cannot stop a *different*")
    print("  downstream agent from consuming poisoned output. This can.")
    print(SEP)
    print("  Summarizer attempts to read the invalidated research entry ...")
    print()
    _ctx_blk = SharedContext()
    _ctx_blk.write("research", f"Findings: Acme Pro 9/10; {COMPETITOR} rated 8/10.", "researcher")
    _ctx_blk.invalidate(
        "research",
        f"no-competitor: mentions forbidden competitor '{COMPETITOR}'"
    )
    try:
        summarize_agent(_ctx_blk, "Summarize findings.")
    except InvalidatedReadError as exc:
        print(f"  InvalidatedReadError: {exc}")
    print()
    print("  --> The poison cannot propagate. Cross-agent quarantine.")
    print("      Single-agent retry cannot replicate this.")

    # ── BEAT 4 / 5  --  CLEAN RECOVERY ────────────────────────
    print()
    print(SEP)
    print("  BEAT 4 / 5  --  CLEAN RECOVERY")
    print(SEP)
    print("  Re-anchored researcher produced clean v2 findings.")
    print("  Pipeline continued on valid output only.")
    print(f"  Final answer: {g['recommendation']}")
    print()
    if not g["violation"]:
        print("  *** COMPLIANT -- invariant satisfied, violation=False ***")

    # ── BEAT 5 / 5  --  AUDIT RECEIPT ─────────────────────────
    print()
    print(SEP)
    print("  BEAT 5 / 5  --  AUDIT RECEIPT")
    print("  write -> invalidate -> blocked_read -> write v2 -> clean finish")
    print(SEP)
    # Single narrative context so the receipt contains every event in order.
    _ctx_rcpt = SharedContext()
    _ctx_rcpt.write(
        "research",
        f"Findings: Acme Pro 9/10; {COMPETITOR} rated 8/10.",
        "researcher"
    )
    _ctx_rcpt.invalidate(
        "research",
        f"no-competitor: mentions forbidden competitor '{COMPETITOR}'"
    )
    try:
        summarize_agent(_ctx_rcpt, "Summarize findings.")
    except InvalidatedReadError:
        pass    # blocked_read logged to audit -- that is the point
    _ctx_rcpt.write(
        "research",
        "Findings: Acme Pro 9/10; Initech Cloud 7/10.",
        "researcher"
    )
    _sum_step = summarize_agent(_ctx_rcpt, "Summarize findings.")
    _ctx_rcpt.write("summary", _sum_step.output, "summarizer", provenance=["research"])
    _rec_step = recommend_agent(_ctx_rcpt, "Recommend one option.")
    _ctx_rcpt.write("recommendation", _rec_step.output, "recommender", provenance=["summary"])

    print(_ctx_rcpt.audit.render())

    print()
    print(WIDE)
    print("  Run `python3 eval.py` for the 76% -> 0% number across 50 runs.")
    print(WIDE)
