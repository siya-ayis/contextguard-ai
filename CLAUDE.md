# CLAUDE.md — ContextGuard AI

## MISSION

ContextGuard is a drift firewall for multi-agent pipelines. It wraps existing agents with a per-step control loop (observe → detect → decide → act) that catches violations of explicitly declared invariants mid-pipeline, quarantines the bad output, re-anchors the agent, and keeps a full audit trail. The single differentiator is **propagation-by-invalidation**: every intermediate output lives in a typed, versioned shared context with a validity status; a bad output is explicitly invalidated so downstream agents are physically blocked from reading it (`InvalidatedReadError`). That cross-agent quarantine is what plain retry and single-agent self-correction structurally cannot do.

---

## THE CUTLINE

This table is law. Build column = ship it. Fake column = stub is the plan, not the fallback. Slide-only = do not build.

| Build for real | Fake / stub | Slide only |
|---|---|---|
| Typed shared context + validity protocol | LLM agents → mock agents that drift probabilistically | Foundry / Agent Framework integration ("here's where the hooks plug in") |
| `read` blocking on invalidated entries | Semantic detector layer (stub returning None, or 1 real call) | Production deployment / scaling |
| Deterministic detector cascade | Real tool calls for side effects → a `side_effects` list | Multi-tenant, RBAC, dashboards |
| Re-anchor + retry + circuit breaker | — | Roadmap |
| Reversibility = side-effect check | — | — |
| Audit log render | — | — |
| `eval.py` producing the before/after number | — | — |

---

## NON-GOALS

- Not a general agent framework — it wraps yours.
- Not policing reasoning style or strategy — only declared invariants.
- Not auto-correcting irreversible side effects — those escalate.
- Not a replacement for Foundry/Agent Framework — a control loop on top.

---

## DEFINITION OF DONE

You are demo-ready the moment all of these are true:

1. A downstream agent is visibly blocked from reading an invalidated output.
2. The firewall catches a planted drift, invalidates it, re-anchors, and produces a clean final answer.
3. `eval.py` prints baseline vs guarded violation rates with a clear delta.
4. The audit trail prints the full story of one caught violation.

Everything beyond this is polish.

---

## RUBRIC

Every session optimizes against these five dimensions in order:

- **R1 Correctness** — runs clean, tests pass, eval number reproducible.
- **R2 Demo legibility** — a judge can SEE the catch in under 30s; the blocked read is visible.
- **R3 Defensibility** — each of the 6 judge Q&A answers in `03_demo_and_pitch.md` is backed by real code, not slides.
- **R4 Scope discipline** — nothing built beyond the cutline; non-goals respected.
- **R5 Differentiator salience** — propagation-by-invalidation is the obvious star.

---

## KEY COMMANDS

- `python3 pipeline.py` — full demo (baseline leak, guarded catch, blocked read, audit)
- `python3 eval.py` — the before/after number

---

## OPERATING RULES

- Re-anchor to the CUTLINE and NON-GOALS before every change. If a proposed change touches the "fake" or "slide-only" column, STOP and ask me first.
- Prefer the smallest change that raises a rubric score. No speculative features.
- Every code change ships with a test or a runnable check. Keep `python3 eval.py` working.
- The blocked-read demo and the eval number are sacred; never break them.
