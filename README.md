# ContextGuard AI

A drift firewall for multi-agent pipelines. Wraps agents with a per-step control loop that catches invariant violations mid-pipeline, quarantines bad output so no downstream agent can consume it, re-anchors the agent, and keeps a full audit trail.

**Key differentiator:** propagation-by-invalidation — a bad output is explicitly invalidated so downstream agents are physically blocked from reading it (`InvalidatedReadError`). Plain retry cannot do this.

---

## Quickstart

No dependencies — pure Python 3.7+.

```bash
git clone https://github.com/siya-ayis/contextguard-ai.git
cd contextguard-ai
python pipeline.py   # full demo: baseline leak → catch → blocked read → recovery → audit
python eval.py       # before/after violation rate across 50 runs
```

## Run tests

```bash
python test_context.py
python test_firewall.py
python test_pipeline.py
```

## Project structure

| File | What it is |
|---|---|
| `context.py` | Typed shared context + validity protocol (`InvalidatedReadError`) |
| `detectors.py` | Detector cascade: deterministic constraints → semantic interface |
| `firewall.py` | Per-step control loop: observe → detect → decide → act |
| `pipeline.py` | 3-agent demo pipeline + `__main__` demo script |
| `eval.py` | Baseline vs. guarded violation rate (50 runs) |
| `CLAUDE.md` | Project mission, cutline, and operating rules |
| `deck.md` | 6-slide pitch deck |
| `demo_script.md` | Word-for-word demo narration + Q&A |

## Where to plug in the real stack

1. **Agents** (`pipeline.py`): replace mock agents with Agent Framework / Foundry / LLM calls. Contract: `(SharedContext, goal) -> StepResult`.
2. **Semantic detector** (`detectors.py`): pass a real `judge` callable to `SemanticCheck` — a Foundry evaluator or LLM call. The deterministic layer always runs first.
3. **Reversibility** (`firewall.py`): populate `StepResult.side_effects` from the agent's actual tool calls. No effectful call committed → reversible → safe to auto-correct.
