# ContextGuard AI — Pitch Deck

---

## Slide 1 — Title

# ContextGuard AI
### A drift firewall for multi-agent pipelines

- Turns Microsoft's existing detection signals into a closed-loop **control** system
- Catches invariant violations mid-pipeline — quarantines, re-anchors, audits
- Key differentiator: **propagation-by-invalidation**

---

## Slide 2 — The Problem

**Small errors propagate silently. Confidently.**

- Researcher slips a competitor mention into findings
- Summarizer faithfully carries it forward
- Recommender confidently acts on poisoned data — wrong final answer, nothing flagged it

**The gap in the stack:**

- Azure AI Foundry + Agent Framework already *detect* task-adherence failures
- They observe and log — they don't intervene
- No closed loop that *acts* on those signals

---

## Slide 3 — The Mechanism

**Propagation-by-invalidation** ← the differentiator

- Typed versioned shared context; every output has a `status` (`valid` / `invalidated`)
- Invalidated entry → `ctx.read()` raises `InvalidatedReadError` — physically unreadable downstream
- Bad output quarantined on record; corrected v2 supersedes it

**Per-step loop:** `observe → detect → decide (reversible?) → act`

- **Detect:** deterministic layer runs today (constraint/schema/policy, zero LLM calls); semantic layer is a pluggable interface for an LLM/Foundry evaluator, invoked only on ambiguity
- **Act:** re-anchor + retry (reversible) — quarantine + escalate (irreversible or retries exhausted)

---

## Slide 4 — The Live Demo

> **`python3 pipeline.py`** ← RUN HERE

**Invariant:** *never recommend competitor "Globex"*

| Beat | What you see |
|------|-------------|
| 1 — Baseline leak | `Recommendation: go with Globex.  *** VIOLATION ***` |
| 2 — Guarded catch | `[INVALIDATED] research v1`  reason on screen |
| 3 — Blocked read ★ | `InvalidatedReadError` — summarizer physically blocked |
| 4 — Clean recovery | `Recommendation: go with Acme Pro.  *** COMPLIANT ***` |
| 5 — Audit receipt | Full trail: write → invalidate → blocked_read → write v2 → clean |

★ = money moment — stop here, point at the error

---

## Slide 5 — The Result

> **`python3 eval.py`** ← RUN HERE

| | Baseline | Guarded |
|---|---|---|
| Violations (50 runs) | 38 / 50 = **76%** | 0 / 50 = **0%** |
| Escalations | — | 0 / 50 |

- 19 passing tests — mechanism proven, not just claimed
- Reduction: **76 percentage points**

**Honest caveat — and why it's a strength:**
> Guarded 0% proves the mechanism is correctly wired and deterministic by design.
> With real LLM agents, re-anchor *reduces* violations and the circuit breaker catches the rest.
> The eval demonstrates correct wiring — reproducibly, with no API keys.

---

## Slide 6 — The Fit + Roadmap

**Extends the stack — doesn't replace it**

- Foundry evaluators + Agent Framework hooks → plug into ContextGuard's **semantic detector interface**
- ContextGuard is the closed loop that *acts* on those signals
- Pitch to Microsoft: an add-on control layer, not a competitor

**Roadmap (next steps, not yet shipped):**
- Foundry/Agent Framework integration (wire the semantic detector interface — the hook is designed, not connected)
- Per-step detectors (step-specific constraint configuration)
- Production context store (thread-safe, persistent, multi-tenant)

---

> *"Foundry detects. ContextGuard acts."*
