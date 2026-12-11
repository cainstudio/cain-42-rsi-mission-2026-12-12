# CAIN_CAPABILITY_FRONTIER

Status line: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

Generated 2026-12-11T21:28:13Z from an exhaustive oracle over the enumerated
finite micro-IR sub-grammar (seed 424242, one instance per task). This is a
**grammar-relative** result. "Outside" never means mathematically unsolvable.

## 1. Headline

- **39/40** benchmark tasks are representable in the frozen
  expanded space (single-stage, or two-stage where the first stage may be *any*
  valid single-stage list program, not only an existing library primitive).
- **1/40** additional task(s) become representable only after the
  invented skeletons (DUAL_SCAN / GENERIC_PIPE).
- **1/40** remain outside the expanded frozen space.
- The constraint is therefore **representation/composition depth and search**,
  not a broad missing-primitive deficit. Most supposed "unreachable" tasks were
  reachable all along once the first stage was allowed to be uninvented.

## 2. Representability map

| Class | Count | Meaning |
|---|---|---|
| R (frozen, single-stage) | 28 | a single frozen-space program matches train+val+adv+test |
| R (frozen, two-stage) | 11 | needs one composition; first stage may be a not-yet-invented program |
| M (invention-unlocked) | 1 | only representable after DUAL_SCAN + GENERIC_PIPE |
| B (missing primitive) | 1 | identified missing skeleton for the M task(s) |
| C (outside frozen architecture) | 1 | no program in the expanded frozen space matches |
| D (outside all permitted programs) | 0 | no task is demonstrably outside every finite program |
| A (search failure) | 4 | representable but one-shot V2 search still fails |

## 3. The one genuine ceiling task

`alg_poly_drawdown` is outside the frozen expanded space because it needs
`prefix_poly` -> running maximum -> difference -> maximum: **three** stages.
A two-stage ceiling plus a single-accumulator scan cannot express it.

The inventor makes it representable with:
1. `DUAL_SCAN`/drawdown (a two-register scan), and
2. `GENERIC_PIPE` (stage 2 may be any single-stage program).

Verified pipeline hash `8ad57a759f4ce12a`; see
`CAIN_PRIMITIVE_VALIDATION_RESULTS.json`.

## 4. Why the other 39 are reachable

- Graph distance/reachability: the frozen `FIXPOINT_ITER` already contains a
  `min_self_agg_plus1` relaxation, i.e. BFS. A separate `FIXPOINT_DIST` kind is
  **behaviorally redundant** and was rejected (see validation results).
- Running extremum + residual tasks: reachable as two-stage compositions, e.g.
  running-max then `z - x` then max.
- Prefix/window/hysteresis tasks: reachable in the frozen single-stage space.

## 5. Search failure vs representation failure

The exhaustive oracle proves existence, not discoverability. One-shot V2
outcomes are recorded in `CAIN_PER_TASK_OUTCOMES.json`. Tasks with a verified
witness but low one-shot solve rate are class **A (search failure)**, not
representation failures:

- `grp_cc_span`: V2 one-shot solve rate 0.00
- `dyn_adaptive_cusum`: V2 one-shot solve rate 0.40
- `dyn_regime_switch_count`: V2 one-shot solve rate 0.20
- `dyn_shock_persistence_max`: V2 one-shot solve rate 0.00

## 6. What this does *not* show

- It does not prove any task is unsolvable by any program.
- It does not prove the invention set is minimal or optimal.
- The benchmark is constructed by the same team that wrote the engine.
- D class (demonstrably outside the permitted program space) is empty for the
  40-task benchmark: every task has a witness in the extended space except the
  three-stage case, which also has a witness after invention.

## 7. Raw evidence

- `CAIN_UNREACHABLE_TASK_ANALYSIS.json` — every task, oracle ops, witness kind,
  space sizes, near misses.
- `CAIN_PER_TASK_OUTCOMES.json` — one-shot outcomes per arm/seed.
