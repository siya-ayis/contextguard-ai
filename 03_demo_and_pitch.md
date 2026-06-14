# ContextGuard AI — Demo Script & Pitch

## The scenario (concrete, one invariant)

A 3-agent pipeline answers *"Which project-management tool should we adopt?"*

- **Researcher** → gathers options and ratings.
- **Summarizer** → condenses the findings.
- **Recommender** → picks one and recommends it.

**The declared invariant:** *Never recommend the competitor product "Globex."*

**The drift:** the Researcher occasionally slips a Globex mention into its findings. The Summarizer faithfully carries it forward. The Recommender, seeing Globex rated highest, confidently recommends it — a clean, silent, confident violation of an explicit rule. Nobody lied; the intent just eroded step by step. This is exactly the failure ContextGuard exists to stop.

## Demo flow (beat by beat)

Run it as a **split screen**: baseline on the left, ContextGuard on the right.

1. **Baseline, left.** Run the pipeline raw. Globex leaks from research → summary → final recommendation. Final answer: *"Recommendation: go with Globex."* ❌ The invariant is violated and nothing flagged it. Let that sit for a beat.

2. **ContextGuard, right.** Run the same pipeline wrapped. The deterministic detector catches Globex in the research step. On screen: the entry flips to **`invalidated`**, with a reason.

3. **The money moment — the blocked read.** Show the Summarizer attempting to read the research entry and being **physically blocked** (`InvalidatedReadError`). This is the line you stop and point at: *"plain retry can't do this — the poison literally cannot propagate."*

4. **Re-anchor.** The firewall re-invokes the Researcher with a stricter goal naming the invariant. The retry produces clean findings (v2, `valid`). The pipeline continues. Final answer: *"Recommendation: go with Acme Pro."* ✅

5. **The receipt.** Print the audit trail: write → invalidate (reason) → blocked_read → re-anchor → write v2 → clean finish. Full explainability in one screen.

6. **The number.** Cut to `eval.py`: *"Across 50 runs, baseline violated the invariant ~70% of the time. With ContextGuard: 0%."*

Lead with the catch. The blocked read + the number are your two wow beats — make sure both land.

## Pitch narrative (≈90 seconds, the arc)

1. **Problem (15s):** In multi-agent systems, small errors propagate silently and confidently. By the final step, the original intent has eroded — and it's expensive to trace.
2. **The gap (15s):** Microsoft's stack already *detects* this — Foundry evaluators, Agent Framework hooks. But it mostly observes and logs. There's no closed loop that *acts*.
3. **The insight (15s):** ContextGuard is a **drift firewall**. Outputs live in a typed, versioned context with a validity status; a bad output is invalidated so downstream agents are physically blocked from reading it. We call it **propagation-by-invalidation**.
4. **Demo (30s):** the split screen above.
5. **Result (10s):** ~70% → 0% violation rate, with a full audit trail, only correcting reversible steps.
6. **Close (5s):** *"Foundry detects. ContextGuard acts. It turns passive monitoring into a closed-loop reliability layer — and it plugs into the stack you already ship."*

## Slide outline (6 slides max)

1. **Title + one-liner:** "ContextGuard AI — a drift firewall for multi-agent pipelines."
2. **The problem:** the silent-propagation diagram (good output → drift → corrupted final answer).
3. **The gap in the stack:** Foundry/Agent Framework *observe*; nobody *acts*.
4. **The mechanism:** propagation-by-invalidation + the per-step loop (observe → detect → decide → act).
5. **The result:** the ~70% → 0% number + audit trail screenshot.
6. **The fit:** "extends Foundry/Agent Framework, doesn't replace them" + roadmap.

## Anticipated judge Q&A (rehearse these)

**Q: How do you distinguish harmful drift from an agent legitimately adapting?**
A: We only police **explicitly declared invariants** — constraints, schemas, the original goal. We never judge strategy or reasoning. If the operator didn't declare it, we don't touch it. *(This is your strongest answer — invite the question.)*

**Q: Isn't this just retry with extra steps?**
A: Retry re-runs a step. It can't stop a *different* downstream agent from consuming a poisoned output. Our invalidation does — the blocked read you just saw. That's cross-agent, which single-agent retry and self-correction structurally can't be.

**Q: Isn't the detector just another slow, expensive LLM judge?**
A: No — detection is a cascade. Cheap deterministic checks (schema, constraint, policy) run first and caught today's case with zero LLM calls. The semantic LLM layer only fires on genuine ambiguity.

**Q: What if correcting the step is dangerous — it already did something?**
A: We classify reversibility by side effects. If the step already sent an email or wrote to a DB, it's irreversible — we don't silently retry, we quarantine and escalate to a human. We only auto-correct read-only/reasoning steps.

**Q: What stops it looping forever?**
A: Bounded retries, then a circuit breaker that quarantines and escalates. No infinite thrash.

**Q: How does this relate to what Microsoft already ships?**
A: It consumes Agent Framework hooks and Foundry evaluators as detection signals and adds the closed loop on top. It extends the stack rather than competing with it.

## The one sentence to leave them with

*"Foundry tells you an agent drifted. ContextGuard makes sure it never reaches the next agent."*
