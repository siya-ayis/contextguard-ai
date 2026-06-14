# ContextGuard AI — Build Plan (2-person team)

The failure mode for this idea is **building the full per-step control loop and demoing nothing**. The plan below exists to stop that. Build the differentiator, fake the rest, put the integration story on slides.

## The cutline (memorize this)

| Build for real | Fake / stub | Slide only |
|---|---|---|
| Typed shared context + validity protocol | LLM agents → mock agents that drift probabilistically | Foundry / Agent Framework integration ("here's where the hooks plug in") |
| `read` blocking on invalidated entries | Semantic detector layer (stub returning None, or 1 real call) | Production deployment / scaling |
| Deterministic detector cascade | Real tool calls for side effects → a `side_effects` list | Multi-tenant, RBAC, dashboards |
| Re-anchor + retry + circuit breaker | — | Roadmap |
| Reversibility = side-effect check | — | — |
| Audit log render | — | — |
| `eval.py` producing the before/after number | — | — |

If you only finish the left column, you still have a winning demo. Everything in the middle column is a 10-minute swap *if* you have time left over.

## Why mock agents are the right call (not a cop-out)

Mock agents that drift with probability `p` let you (a) produce a clean, reproducible eval number without API keys or rate limits, (b) trigger the exact drift scenario on demand during the live demo, and (c) keep the demo fast. Say this explicitly to judges: *"agents are stubbed so the reliability behavior is deterministic and reproducible; the real integration point is the Agent Framework hook, shown here."* That reads as good engineering, not laziness.

## Timeline (assumes ~24 build hours; compress/expand by phase)

**Phase 0 — Align (1h, together).** Lock the demo scenario and the one invariant. Agree the cutline above. Do not start coding until the scenario is fixed.

**Phase 1 — Core engine (6–7h).** Shared context protocol, invalidation + blocked read, detector cascade, firewall loop with reversibility + circuit breaker. *This is the product.* The scaffold already implements this — Phase 1 is "understand it, harden it, write tests for the blocked read."

**Phase 2 — Pipeline + eval (5–6h).** The 3-agent demo pipeline, baseline vs guarded runners, `eval.py` number. The scaffold has a working version — Phase 2 is "make the scenario yours and make the number convincing."

**Phase 3 — Demo surface (5–6h).** A simple split-screen visual (left = baseline, competitor leaks to final answer; right = guarded, caught + re-anchored + clean) and the audit-trail printout as the "receipt." A terminal side-by-side is enough; a tiny web UI is a bonus, not a requirement.

**Phase 4 — Pitch + buffer (4h, together).** Slides (see 03_demo_and_pitch.md), rehearse twice, prep the Q&A answers, leave real buffer for the thing that breaks.

## Task split (2 people)

**Person A — "Engine."** Owns the core: shared context, detector cascade, firewall, reversibility, circuit breaker, audit log, tests. Owns the answers to the hard technical Q&A (drift definition, reversibility, why-not-just-retry).

**Person B — "Story."** Owns the pipeline scenario, the eval + the number, the demo surface (split-screen + audit printout), and the slide deck. Owns the narrative and runs the live demo.

They meet at the `SharedContext` / agent interface — agree that contract in Phase 0 and you can work in parallel without stepping on each other.

## Risk register

| Risk | Mitigation |
|---|---|
| Loop spins / thrashes live | Circuit breaker is in the core from hour one. Cap retries at 2. |
| "This is just retry" objection | Lead the demo with the **blocked read** — show a downstream agent physically denied the poisoned output. Retry can't do that. |
| "This is just an LLM judge" objection | Deterministic layer runs first and catches the demo case with zero LLM calls. |
| No quantitative result by demo time | `eval.py` works on day one with mocks. The number exists before the UI does. |
| Over-scoping into real LLM agents | Mock agents are the *plan*, not the fallback. Only swap in real calls after the left column is done and rehearsed. |

## Definition of done (MVP cutline)

You are demo-ready the moment all of these are true:
1. A downstream agent is visibly blocked from reading an invalidated output.
2. The firewall catches a planted drift, invalidates it, re-anchors, and produces a clean final answer.
3. `eval.py` prints baseline vs guarded violation rates with a clear delta.
4. The audit trail prints the full story of one caught violation.

Everything beyond this is polish.
