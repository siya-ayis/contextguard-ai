# ContextGuard AI — Scaffold

A runnable skeleton of the drift firewall. No API keys needed — agents are mocked so
the eval is reproducible and the demo is on-demand. Pure standard library.

## Files
- `context.py` — typed shared context + validity protocol + audit log *(the differentiator)*
- `detectors.py` — layered detector cascade (deterministic first, semantic on escalation)
- `firewall.py` — the control loop: detect → reversibility gate → invalidate + re-anchor → circuit breaker
- `pipeline.py` — 3-agent demo (research → summarize → recommend) with planted drift
- `eval.py` — produces the baseline-vs-guarded violation-rate number

## Run

```bash
python3 pipeline.py   # full demo: baseline leak, guarded catch, blocked read, audit trail
python3 eval.py       # the number: ~70% -> 0% across 50 runs
```

No dependencies. Python 3.10+.

## Where the real Microsoft stack plugs in

1. **Agents** (`pipeline.py`): replace the mock agents with Agent Framework / Foundry / LLM
   calls. The `Agent` contract is `(SharedContext, goal) -> StepResult`.
2. **Semantic detector** (`detectors.py`): pass a real `judge` to `SemanticCheck` that calls a
   Foundry task-adherence / intent-resolution evaluator. The deterministic layer still runs first.
3. **Reversibility** (`firewall.py`): populate `StepResult.side_effects` from the agent's actual
   tool calls. No effectful call committed → reversible → safe to auto-correct.

## The two things to demo
1. The **blocked read** — `demo_blocked_read()` in `pipeline.py`. A downstream agent is physically
   denied an invalidated output. Retry can't do this.
2. The **number** — `eval.py`. One slide, big delta.
