# CAIN_GENERATIONAL_INHERITANCE_REPORT

Status line: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

## What was inherited

The trusted registry contains only primitives that passed train+val+adv, the untouched
held-out test, boundary tests, and behavioural novelty versus V0, Cl_2(V0) and the
existing library. Task-specific pipeline instances and the redundant FIXPOINT_DIST kind
were **not** promoted.

| Primitive | Kind | Out | AST | Discovered on |
|---|---|---|---|---|
| `primitives/dual_scan_above_half_rmax_run_max_b` | DUAL_SCAN | int | 23 | seq_longest_above_half_rmax |
| `primitives/dual_scan_drawdown_last_b` | DUAL_SCAN | int | 18 | alg_poly_drawdown |
| `primitives/dual_scan_range_span_span_vec` | DUAL_SCAN | list | 15 | seq_prefix_range_span |

## Does inheritance create measurable improvement?

- **DEV_RESULTS**: V2_FULL - V2_NO_REGISTRY = +0.0333 (95% CI +0.0333 to +0.0333); improvements/regressions = 12/0; largest regression +0.0000 (0 means no seed regressed).
- **CONFIRM_V2_A**: V2_FULL - V2_NO_REGISTRY = +0.0333 (95% CI +0.0333 to +0.0333); improvements/regressions = 30/0; largest regression +0.0000 (0 means no seed regressed).
- **CONFIRM_V2_B**: V2_FULL - V2_NO_REGISTRY = +0.0333 (95% CI +0.0333 to +0.0333); improvements/regressions = 30/0; largest regression +0.0000 (0 means no seed regressed).

Interpretation: the inherited drawdown primitive plus the generic-pipeline
composition unlocks exactly one previously unreachable benchmark task
(`alg_poly_drawdown`, 1/30 of the final evaluation = +0.0333), which is precisely
the measured mean difference. The effect is real but **narrow**; it is not evidence
of broad compounding.

## Negative transfer, redundancy and regressions

| Source | Arm | Mean library | Duplicate sigs/seed | Mean AST | Entries with failed test |
|---|---|---|---|---|---|
| DEV_RESULTS | HUMAN | 22.0 | 0.0 | 11.92 | 0 |
| DEV_RESULTS | AI_SG | 24.25 | 0.0 | 12.23 | 0 |
| DEV_RESULTS | V2_FULL | 25.17 | 0.0 | 12.94 | 0 |
| DEV_RESULTS | V2_NO_INVENT | 22.83 | 0.0 | 11.84 | 0 |
| DEV_RESULTS | V2_NO_ADAPT | 25.42 | 0.0 | 12.88 | 0 |
| DEV_RESULTS | V2_NO_REGISTRY | 24.58 | 0.0 | 12.41 | 0 |
| DEV_RESULTS | RANDOM | 23.92 | 0.0 | 12.34 | 0 |
| CONFIRM_V2_A | HUMAN | 21.97 | 0.0 | 11.82 | 0 |
| CONFIRM_V2_A | AI_SG | 23.7 | 0.0 | 12.1 | 0 |
| CONFIRM_V2_A | V2_FULL | 25.53 | 0.0 | 13.03 | 0 |
| CONFIRM_V2_A | V2_NO_INVENT | 22.9 | 0.0 | 11.88 | 0 |
| CONFIRM_V2_A | V2_NO_REGISTRY | 24.8 | 0.0 | 12.33 | 0 |
| CONFIRM_V2_A | V2_NO_ADAPT | 25.6 | 0.0 | 13.04 | 0 |
| CONFIRM_V2_A | RANDOM | 23.1 | 0.0 | 12.11 | 0 |
| CONFIRM_V2_B | HUMAN | 21.97 | 0.0 | 11.9 | 0 |
| CONFIRM_V2_B | AI_SG | 24.17 | 0.0 | 12.24 | 0 |
| CONFIRM_V2_B | V2_FULL | 25.83 | 0.0 | 13.28 | 0 |
| CONFIRM_V2_B | V2_NO_INVENT | 23.33 | 0.0 | 12.03 | 0 |
| CONFIRM_V2_B | V2_NO_REGISTRY | 25.0 | 0.0 | 12.51 | 0 |
| CONFIRM_V2_B | V2_NO_ADAPT | 25.97 | 0.0 | 13.27 | 0 |
| CONFIRM_V2_B | RANDOM | 23.33 | 0.0 | 12.26 | 0 |

- No V2 library entry with `test_passed=False` was observed (strict admission).
- Duplicate behavioural signatures are counted within a seed; zero duplicates means the
  semantic dedup gate plus the novelty gate are doing their job.
- Negative transfer is bounded by the paired regression counts above. A single task
  accounts for the registry effect, so the mechanism should be described as
  'unlocking a depth-3 family', not as general knowledge compounding.

## Efficiency

| Arm | Capability per 1k full ops (dev) |
|---|---|
| HUMAN | 0.03713 |
| AI_SG | 0.0225 |
| V2_FULL | 0.03237 |
| V2_NO_INVENT | 0.02782 |
| V2_NO_ADAPT | 0.02767 |
| V2_NO_REGISTRY | 0.02984 |
| RANDOM | 0.02303 |

V2_FULL is both more capable and more compute-efficient than AI_SG: it solves more
tasks with fewer full-ledger operations. It remains slightly less efficient per
operation than the human design, because it spends operations on invention phases.

## Verdict

Inheritance is **verified but narrow**: +0.0333 on the final task set, exactly the one
unlocked depth-3 task. There is no evidence in these runs that inherited primitives
compound super-linearly. AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. LEVEL E: NOT ESTABLISHED.
