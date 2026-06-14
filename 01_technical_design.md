# ContextGuard AI — Technical Design

**One-liner:** A drift firewall for multi-agent pipelines. It turns Microsoft's existing *detection* signals (Foundry evaluators, Agent Framework hooks) into a closed-loop *control* system that catches violations of declared invariants mid-pipeline, quarantines the bad output so no downstream agent can consume it, re-anchors the agent, and keeps a full audit trail.

**The differentiator (say this in one breath):** *propagation-by-invalidation* — intermediate outputs live in a typed, versioned shared context with a validity status; a bad output is explicitly invalidated so downstream agents are physically blocked from reading it. That is the thing plain retry and single-agent self-correction cannot do.

---

## 1. Problem

In multi-agent pipelines, a small error in an early step silently propagates: the researcher mentions something it shouldn't, the summarizer faithfully carries it forward, the recommender confidently acts on it. By the final step the original task intent has eroded and the failure is expensive to trace.

Microsoft's stack already *sees* a lot of this. Azure AI Foundry has evaluators for task adherence and intent resolution; Agent Framework exposes execution hooks. But these tools largely **observe and log** — they don't intervene. ContextGuard is the missing closed loop on top of that telemetry.

## 2. What "drift" means here (read this before anything else)

Drift is **a violation of an explicitly declared invariant** — a constraint, an output schema, or the original task goal. It is **not** "the agent changed strategy" or "the wording is different."

This distinction is the whole safety story. An agent that legitimately adapts to new information is doing its job; correcting it would make the system dumber. ContextGuard polices **declared invariants only** and stays out of the agent's reasoning. We never touch a step unless it breaks a contract the operator wrote down.

> If a judge asks "how do you tell harmful drift from legitimate adaptation?" — the answer is this section. We don't guess intent; we check declared invariants.

## 3. Architecture — the per-step control loop

Each step in the pipeline runs through the same spine:

```
        ┌─────────── ContextGuard wraps every step ───────────┐
        │                                                      │
 goal → │  OBSERVE → DETECT → DECIDE (safe?) → ACT             │ → next step
        │   (run     (cascade) (reversible?)   (re-anchor /    │
        │    agent)                             invalidate /   │
        │                                       escalate)      │
        └──────────────────────────────────────────────────────┘
                              │
                       Typed shared context  ← every read/write/invalidate logged
```

ContextGuard is middleware: it wraps each agent call, it does not replace the agent.

## 4. Component 1 — Typed shared context + validity protocol  *(the differentiator)*

Every intermediate output is an `Entry` with this protocol:

| field | purpose |
|---|---|
| `value` | the output payload |
| `status` | `valid` \| `invalidated` |
| `version` | bumps on each rewrite (corrected output is v2, v3…) |
| `reason` | why it was invalidated (drives the audit + the demo) |
| `producer` | which agent wrote it |
| `provenance` | which entries it was derived from |

Rules:
- A `read` of an `invalidated` entry **raises `InvalidatedReadError`**. Downstream agents are physically blocked from consuming poison. This is propagation-by-invalidation, made literal.
- Invalidation is a **quarantine**, not a delete — the bad version stays on record for audit; a corrected `valid` version supersedes it at a higher version number.

This is the one mechanism to demo on screen. Everything else is supporting cast.

## 5. Component 2 — Layered detector cascade

Detection is a **cascade**, cheapest first. Do not lead with an LLM judge.

1. **Deterministic layer (always runs):** schema validation, constraint assertions, policy/regex rules, output-type contracts. Fast, free, reliable. This is the common path.
2. **Semantic layer (escalation only):** an LLM / Foundry evaluator, invoked **only** when the deterministic layer is ambiguous.

This kills the "isn't this just another slow, expensive LLM-as-judge?" objection. Most violations never reach layer 2.

## 6. Component 3 — Reversibility classifier (the safety gate)

ContextGuard only auto-corrects **reversible** steps. Reversibility is defined concretely as **side-effect classification**:

- **Reversible** = no committed external effects yet (read-only, pure reasoning, draft-only). Safe to invalidate and retry.
- **Irreversible** = the step already sent an email, wrote to a DB, called an effectful API. Do **not** silently retry — escalate.

Mechanically: inspect the step's tool calls. No effectful tool call committed → reversible. This turns "we only correct reversible steps" from an assertion into something you can point at in code.

## 7. Component 4 — Correction controller + circuit breaker

On a detected violation in a reversible step:
1. Write the bad output, then **invalidate** it (so it's on record *and* quarantined).
2. **Re-anchor**: re-invoke the agent with a stricter goal that names the broken invariant explicitly.
3. **Retry**, bounded by `max_retries`.
4. On retries exhausted, or any irreversible step → **quarantine + escalate** to human/audit. No infinite thrash.

The circuit breaker + escalation path is two lines on the diagram and signals production maturity to judges.

## 8. Component 5 — Audit trail

Every `write`, `read`, `blocked_read`, `invalidate`, `re-anchor`, and `escalate` is logged with key, version, producer, status, and reason. This is your "explainability" story and your debugging surface. In the demo it's the receipt that proves the catch.

## 9. Microsoft stack integration (positioning)

Frame ContextGuard as **extending** the stack, not paralleling it:

- **Detection signals in:** consume Agent Framework execution hooks and Foundry task-adherence / intent-resolution evaluators *as* the semantic layer of the cascade.
- **Control loop out:** ContextGuard is the closed loop that *acts* on those signals.

Pitch line: *"Foundry already detects task-adherence failures. ContextGuard is the firewall that acts on them in real time."*

## 10. Evaluation plan (bring one number)

Run the 3-agent pipeline N times on a scenario with a known invariant, with and without ContextGuard, and report the delta:

> *"Final-answer invariant-violation rate dropped from ~70% to 0% across 50 runs."*

The scaffold's `eval.py` produces exactly this number out of the box. One slide with this delta beats three slides of architecture.

## 11. Non-goals (say these out loud — scope discipline reads as senior)

- Not a general agent framework — it wraps yours.
- Not policing reasoning style or strategy — only declared invariants.
- Not auto-correcting irreversible side effects — those escalate.
- Not a replacement for Foundry/Agent Framework — a control loop on top.
