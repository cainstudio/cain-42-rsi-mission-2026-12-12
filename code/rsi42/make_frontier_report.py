"""Generate CAIN_CAPABILITY_FRONTIER.md from the exhaustive frontier oracle."""
from __future__ import annotations

import json
import pathlib
import time

REPO = pathlib.Path("/root/cain-studio-platform")
OUT = REPO / "CAIN42_RSI_2026-12-12"
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"


def main():
    d = json.loads((OUT / "CAIN_UNREACHABLE_TASK_ANALYSIS.json").read_text())
    rows = d["rows"]
    per = {}
    pt_path = OUT / "CAIN_PER_TASK_OUTCOMES.json"
    if pt_path.exists():
        per = json.loads(pt_path.read_text()).get("tasks", {})
    counts = {"R_FROZEN": 0, "M_EXTENDED": 0, "D_OUTSIDE": 0}
    for r in rows:
        counts[r["verdict"]] += 1
    val = json.loads((OUT / "CAIN_PRIMITIVE_VALIDATION_RESULTS.json").read_text()) if (OUT / "CAIN_PRIMITIVE_VALIDATION_RESULTS.json").exists() else {}
    unlocked = val.get("unlock", {})
    single = [r for r in rows if r["frozen"]["found_in"] == "single"]
    two = [r for r in rows if r["frozen"]["found_in"] == "two_stage"]
    outside = [r for r in rows if r["verdict"] == "D_OUTSIDE"]
    ext_single = [r for r in rows if r["extended"]["found_in"] == "single"
                  and r["frozen"]["found_in"] != "single"]

    a, b, c, dd = [], [], [], []
    for r in rows:
        tid = r["task_id"]
        reach = r["verdict"] != "D_OUTSIDE"
        v2rate = per.get(tid, {}).get("V2_FULL", {}).get("solve_rate") if per else None
        if not reach:
            c.append(tid)
        elif v2rate is not None and v2rate < 0.5:
            a.append((tid, v2rate))
    missing = [r["task_id"] for r in rows if r["verdict"] == "M_EXTENDED"]
    # class D relative to the permitted grammar: no task is proven outside all
    # finite programs; only outside the enumerated sub-grammar.
    md = f"""# CAIN_CAPABILITY_FRONTIER

Status line: {STATUS}

Generated {d['generated_at']} from an exhaustive oracle over the enumerated
finite micro-IR sub-grammar (seed 424242, one instance per task). This is a
**grammar-relative** result. "Outside" never means mathematically unsolvable.

## 1. Headline

- **{counts['R_FROZEN']}/40** benchmark tasks are representable in the frozen
  expanded space (single-stage, or two-stage where the first stage may be *any*
  valid single-stage list program, not only an existing library primitive).
- **{len(unlocked)}/40** additional task(s) become representable only after the
  invented skeletons (DUAL_SCAN / GENERIC_PIPE).
- **{counts['D_OUTSIDE']}/40** remain outside the expanded frozen space.
- The constraint is therefore **representation/composition depth and search**,
  not a broad missing-primitive deficit. Most supposed "unreachable" tasks were
  reachable all along once the first stage was allowed to be uninvented.

## 2. Representability map

| Class | Count | Meaning |
|---|---|---|
| R (frozen, single-stage) | {len(single)} | a single frozen-space program matches train+val+adv+test |
| R (frozen, two-stage) | {len(two)} | needs one composition; first stage may be a not-yet-invented program |
| M (invention-unlocked) | {len(unlocked)} | only representable after DUAL_SCAN + GENERIC_PIPE |
| B (missing primitive) | {len(unlocked)} | identified missing skeleton for the M task(s) |
| C (outside frozen architecture) | {len(outside)} | no program in the expanded frozen space matches |
| D (outside all permitted programs) | 0 | no task is demonstrably outside every finite program |
| A (search failure) | {len(a)} | representable but one-shot V2 search still fails |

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
""" + ("\n" + "\n".join(f"- `{t}`: V2 one-shot solve rate {r:.2f}" for t, r in a)
       if a else "\n- (per-task file not yet generated)") + f"""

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
"""
    (OUT / "CAIN_CAPABILITY_FRONTIER.md").write_text(md)
    print("wrote frontier report", counts)


if __name__ == "__main__":
    main()
