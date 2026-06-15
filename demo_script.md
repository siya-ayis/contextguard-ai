# ContextGuard AI — Demo Script

---

## FULL NARRATION (5 beats, ~3 minutes)

Run `python3 pipeline.py` before you speak. Scroll slowly — let the output land.

---

### Beat 1 — Baseline Leak
*Screen: `Final answer: Recommendation: go with Globex. *** VIOLATION ***`*

"We have a 3-agent pipeline that answers a product recommendation question.
The declared invariant is simple: never recommend our competitor, Globex.
Watch what happens without ContextGuard — the researcher slips Globex into its findings,
the summarizer faithfully carries it forward, the recommender confidently acts on poisoned data.
Final answer: go with Globex. The invariant is broken, and nothing flagged it."

---

### Beat 2 — Guarded Catch
*Screen: `[INVALIDATED] research v1  status=INVALIDATED  reason="no-competitor: ..."`*

"Same pipeline, same drift — now with ContextGuard wrapping every step.
The firewall catches Globex in the research output and flips the entry to INVALIDATED,
with the exact violation reason printed on screen.
A re-anchor is issued: the researcher is retried with an explicit constraint naming the rule it broke.
Caught by the deterministic layer — zero LLM calls."

---

### Beat 3 — Blocked Read  ★ STOP HERE ★
*Screen: `InvalidatedReadError: 'research' (v1) was invalidated ... Consumer 'summarizer' is blocked from reading it.`*

"Here's what makes this different from retry.
The summarizer tries to read that poisoned research entry — and gets an `InvalidatedReadError`.
Not told to skip it. Physically blocked.
This is propagation-by-invalidation: the poison cannot travel to the next agent.
Plain retry re-runs a step; it cannot stop a *different* downstream agent. This can."

*(Pause. Let it sit.)*

---

### Beat 4 — Clean Recovery
*Screen: `Final answer: Recommendation: go with Acme Pro. *** COMPLIANT ***`*

"The re-anchored researcher produced clean v2 findings.
The pipeline continued on valid output only.
Final answer: Acme Pro. Compliant. Invariant satisfied, violation equals false."

---

### Beat 5 — Audit Receipt
*Screen: two audit trails — recovery run, then escalation run*

"Here's the receipt. Two real runs, two real trails.
Recovery: write v1, invalidate, write v2 re-anchored, reads, clean finish.
Escalation: write v1, invalidate, blocked read — pipeline stops there, quarantine holds.
Every event logged, every consumer named. Full explainability, one screen."

---

### Close
*Switch to `python3 eval.py`*

"Across 50 runs: baseline 76% violation rate, guarded 0%, zero escalations.
Foundry detects. ContextGuard acts."

---

## TIMING CUTS

### 90-second version — beats 1 → 3 → 4 + number

| Segment | What to say | Time |
|---|---|---|
| Beat 1 | Baseline leak only — stop at `VIOLATION` | ~20s |
| Beat 3 | Jump straight to blocked read — `InvalidatedReadError`, name the differentiator | ~25s |
| Beat 4 | Clean recovery — `Acme Pro`, `COMPLIANT` | ~15s |
| Eval | Switch to `eval.py`, read the two numbers aloud | ~15s |
| **Total** | | **~75s** |

*Cut beats 2 and 5. Go: violation → blocked read → clean answer → number.*

---

### 3-minute version — all 5 beats + fit slide

| Segment | Time |
|---|---|
| Beat 1 — baseline leak | ~20s |
| Beat 2 — guarded catch | ~25s |
| Beat 3 — blocked read | ~25s |
| Beat 4 — clean recovery | ~15s |
| Beat 5 — audit receipt | ~20s |
| Eval number + caveat | ~15s |
| Slide 6 — fit + closing line | ~20s |
| **Total** | **~140s** |

---

## Q&A

*(Answers are one sentence each — except Q1, which needs the full explanation.)*

---

**Q1 — Isn't the guarded 0% just because the mock agents are designed to succeed on retry?**

Yes, and that's the point: the mock agents are explicit stubs so the mechanism is
deterministic and reproducible — we say this in the code.
The 0% proves the wiring is correct, not that LLM agents are perfect.
With a real LLM researcher, re-anchor *reduces* violations on retry because the constraint
is now named explicitly in the goal; persistent failures trip the circuit breaker and escalate.
The eval demonstrates correct wiring reproducibly, without API keys or rate limits.
That's good engineering, not a cop-out.

---

**Q2 — Isn't this just retry with extra steps?**

Retry re-runs the same step — it cannot stop a *different* downstream agent from consuming
a poisoned output; the `InvalidatedReadError` you just saw does, and that's cross-agent
quarantine that single-agent retry structurally cannot replicate.

---

**Q3 — Isn't the detector just another slow, expensive LLM judge?**

No — detection is a cascade: cheap deterministic checks (schema, constraint, policy) run
first and caught today's case with zero LLM calls; the semantic LLM layer only fires on
genuine ambiguity the deterministic layer can't resolve.

---

**Q4 — What if the step is already irreversible — it sent an email, wrote to a database?**

We classify reversibility by side effects: if a step committed external effects, we don't
silently retry — we quarantine and escalate to a human; only read-only, pure-reasoning steps
are auto-corrected.

---

**Q5 — How do you tell harmful drift from an agent legitimately adapting?**

We only police explicitly declared invariants — constraints, schemas, the original goal;
we never judge strategy or reasoning, so if the operator didn't write it down, we don't
touch it. *(Invite this question — it's the sharpest answer we have.)*

---

**Q6 — How does this relate to what Microsoft already ships?**

ContextGuard consumes Foundry evaluators and Agent Framework hooks as the detection signals
feeding its semantic layer, then adds the closed loop that acts on them — it extends the
stack rather than competing with it.
