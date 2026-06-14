# PLAN.md — ContextGuard: Path to Definition of Done

## Scaffold status

The scaffold already covers the entire **build** column and the entire **fake** column:

| File | What's done |
|---|---|
| `context.py` | `SharedContext`, `Entry`, `InvalidatedReadError`, `AuditLog` — complete |
| `detectors.py` | `ConstraintCheck` (layer 1), `SemanticCheck` stub (layer 2), `DetectorCascade` — complete |
| `firewall.py` | `DriftFirewall.run_step`, reversibility gate, re-anchor, circuit breaker — complete |
| `pipeline.py` | 3-agent scenario, `run_baseline`, `run_guarded`, `demo_blocked_read` — complete |
| `eval.py` | before/after violation rate over N runs — complete |
| Fake column | mock agents with probabilistic drift, `side_effects` list, semantic stub — complete |

**What is missing: tests, eval verification, demo legibility.** Every task below addresses exactly one of those three gaps.

---

## Critical path

```
T1 (test context) ──► T2 (test firewall) ──► T5 (DoD check)
                                              ▲
T3 (eval verify) ────────────────────────────┤
                                              │
T4 (demo legibility) ────────────────────────┘
```

T1 → T2 is the longest chain. T3 and T4 are independent of each other and of T2; they can run in parallel with it. T5 blocks on all four.

---

## Slice 1 — Core Hardened
*Ends when: `python3 test_context.py && python3 test_firewall.py` both exit 0.*

### T1 — Unit tests for SharedContext and InvalidatedReadError
**Files:** `test_context.py` (new)  
**Cutline:** BUILD  
**Done check:** `python3 test_context.py` exits 0 with cases covering:
- valid `write` then `read` returns the value
- `read` of an invalidated entry raises `InvalidatedReadError`
- `invalidate` sets `status=INVALIDATED` and records a reason
- `audit.events` contains `write`, `invalidate`, `blocked_read` records in the right order
- provenance is stored on the entry

### T2 — Unit tests for DriftFirewall
**Files:** `test_firewall.py` (new)  
**Depends on:** T1 (shared context semantics confirmed)  
**Cutline:** BUILD  
**Done check:** `python3 test_firewall.py` exits 0 with cases covering:
- clean step on first attempt → outcome `"passed"`, `attempts == 1`
- drifting reversible step → outcome `"corrected"` after retry, v2 entry is `valid`
- drifting irreversible step (`side_effects` non-empty) → outcome `"escalated"` immediately (no retry)
- drifting reversible step exhausts `max_retries` → outcome `"escalated"` via circuit breaker

---

## Slice 2 — Eval Locked
*Ends when: `python3 eval.py` reliably prints ≥ 60% baseline, 0% guarded.*

### T3 — Verify (and if needed tune) the eval number
**Files:** `eval.py`  
**Cutline:** BUILD  
**Done check:** `python3 eval.py` (default args: n=50, drift_prob=0.7, seed=42) prints baseline ≥ 60% violation rate and guarded = 0%. If numbers are off, adjust `drift_prob` or `seed` — the mechanism is what matters, not the exact params.

---

## Slice 3 — Demo Legible
*Ends when: `python3 pipeline.py` lets a cold reader see the catch in under 30 seconds.*

### T4 — Restructure pipeline.py `__main__` for judge legibility
**Files:** `pipeline.py`  
**Cutline:** BUILD  
**Done check:** `python3 pipeline.py` output clearly presents all four Definition-of-Done moments in order:
1. **Baseline leak** — final answer shows Globex, violation flagged
2. **Guarded catch** — entry status visibly flips to `invalidated` with reason printed on screen
3. **Blocked read** — `InvalidatedReadError` shown as the highlighted "money moment"; label it explicitly
4. **Clean recovery** — re-anchored final answer shows Acme Pro, violation = False
5. **Audit receipt** — full trail of write → invalidate → blocked_read → re-anchor → write v2

A cold reader must be able to identify beats 2 and 3 without any explanation in under 30 seconds.

---

## Slice 4 — Definition of Done Verified
*Ends when: all four DoD items are confirmed true by running the two key commands.*

### T5 — End-to-end verification (no code changes)
**Files:** none  
**Depends on:** T1, T2, T3, T4  
**Cutline:** BUILD  
**Done check:** Both commands run clean, all four DoD items confirmed:

1. ☐ A downstream agent is visibly blocked from reading an invalidated output (`python3 pipeline.py` shows `InvalidatedReadError`)
2. ☐ The firewall catches planted drift, invalidates, re-anchors, and produces a clean final answer (`python3 pipeline.py`)
3. ☐ `eval.py` prints baseline vs guarded violation rates with a clear delta (`python3 eval.py`)
4. ☐ The audit trail prints the full story of one caught violation (`python3 pipeline.py`)

---

## Rubric coverage per task

| Task | R1 Correctness | R2 Demo legibility | R3 Defensibility | R4 Scope discipline | R5 Differentiator salience |
|---|---|---|---|---|---|
| T1 test_context.py | ✓ | | ✓ blocked-read is code, not a claim | | ✓ invalidation is the test subject |
| T2 test_firewall.py | ✓ | | ✓ circuit breaker, escalation in code | | |
| T3 eval verify | ✓ | ✓ number is the second wow beat | | | |
| T4 demo legibility | | ✓ primary target | ✓ every Q&A answer is visible in output | | ✓ money moment is labeled |
| T5 DoD check | ✓ | ✓ | ✓ | ✓ | ✓ |

---

## Out of scope (cutline enforcement)

These do not appear in any task above and must not be built:

- Web UI or split-screen browser demo — slide-only
- Real LLM / Foundry / Agent Framework calls — fake column; swap only after T5 is green
- Semantic detector upgrade — fake column (stub returning `None` is the plan)
- Multi-tenant, RBAC, dashboards, deployment — slide-only
- Any feature not required to make a DoD item true
