# HDA-1 — Why the human-designed improver wins, and an AI-designed procedure that beats it

Status line: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

**Verdict (preregistered, both seed sets): AI_DESIGN_BEATS_HUMAN_DESIGN.**
Internal result, not independently verified. Designed by Claude (an AI model); no CAIN
component improved itself, so this is **not** evidence of recursive self-improvement.

## Result (fresh drand seeds, 30 per set, equal nominal budget, multiplier 6)

| | Seed set A | Seed set B |
|---|---|---|
| Human-designed procedure | 0.821 | 0.832 |
| AI-designed procedure (AI_SG) | 0.897 | 0.891 |
| Paired difference | **+0.076** (95% CI +0.063 to +0.088) | **+0.059** (95% CI +0.046 to +0.072) |
| Full-ledger compute ratio | 1.88× | 1.87× |
| Transfer to unseen domain | +0.130 | +0.147 |
| False positives | 0 | 0 |

Bar: mean ≥ 0.05, CI lower bound > 0, compute ratio ≤ 3, 0 false positives, on both sets. Met on both.

## Why the human design wins over the CAIN-42 default (ablation, both sets)
- Fail-fast screening is the main lever (removing it costs 0.027–0.038 and triples compute).
- Semantic dedup and adversarial-screen-first contribute exactly 0.
- Memory boost slightly hurts (removing it gains 0.006–0.008).
- Diagnostic prior mainly saves compute.

## Why the AI design beats the human design
Diagnosis on development seeds: the human design's failures were **stream-exhausted, not
budget-bound** (cap of 500 candidates, 280 sampled compositions), so it cannot convert
budget into capability (4× and 6× budget changed nothing). Mechanisms:
1. **Budget-filled stream** — same ranking, no cap, full search space; +0.063 / +0.051 alone.
2. **Sub-goal composition** — first stages may be not-yet-invented programs; +0.012 / +0.008 on top (significant on set A only).

## Limits (do not drop)
- Constructed micro-IR task domains; same team wrote engine, tasks and analysis.
- The win is bought with compute: per 1,000 operations the human design is more efficient
  (0.038 vs 0.022). The claim is about equal nominal budget, not equal actual compute.
- Candidate chosen as best of ~8 on development seeds; fresh seeds address selection bias.
- Deviation D1 (HDA1_DEVIATIONS.json) does not change the decision.
- 0 independent replications; no external reviewer.

Reproduce: `python3 -I cain/hda/verify_hda1_offline.py artifacts/hda` (recomputes everything from raw rows; 38/38 PASS).
