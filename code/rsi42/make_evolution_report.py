"""Generate CAIN_FINAL_EVOLUTION_REPORT.md from all measured evidence."""
from __future__ import annotations

import json
import pathlib
import statistics as st
import time

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"


def load(n):
    p = OUT / n
    return json.loads(p.read_text()) if p.exists() else None


def main():
    res = load("CAIN_SECOND_ORDER_RSI_RESULTS.json") or {}
    dev = load("DEV_RESULTS.json") or {}
    ca = load("CONFIRM_V2_A.json") or {}
    cb = load("CONFIRM_V2_B.json") or {}
    rconf = load("RSI_CONFIRM_RESULTS.json") or {}
    weak = load("RSI_FROM_WEAK_EXPLORATORY.json") or {}
    extra = load("DEV_EXTRA_ARMS.json") or {}
    rsi_adopt = 0
    rsi_meta_evals = 0
    rsi_levers: dict[str, int] = {}
    for sd in (rconf.get("salts") or {}).values():
        for r in sd.get("rows", []):
            if r.get("arm") == "RECURSIVE" and "error" not in r:
                for g in r.get("rows", []):
                    if g.get("meta"):
                        rsi_meta_evals += 1
                        if g["meta"].get("adopted"):
                            rsi_adopt += 1
                            lev = g["meta"]["adopted"]
                            rsi_levers[lev] = rsi_levers.get(lev, 0) + 1
    front = load("CAIN_UNREACHABLE_TASK_ANALYSIS.json") or {}
    val = load("CAIN_PRIMITIVE_VALIDATION_RESULTS.json") or {}
    inh = load("CAIN_CROSS_DOMAIN_TRANSFER_RESULTS.json") or {}
    v = res.get("verdicts", {})
    saltA = res.get("salts", {}).get("A", {})
    saltB = res.get("salts", {}).get("B", {})
    devs = dev.get("summary", {})
    counts = val.get("counts", {})
    rows = front.get("rows", [])
    reach = sum(1 for r in rows if r["verdict"] != "D_OUTSIDE")

    md = f"""# CAIN_FINAL_EVOLUTION_REPORT — CAIN-42 RSI Mission

Status line: **{STATUS}**

Generated: {time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

## 0. Executive verdict

| Claim | Verdict | Evidence |
|---|---|---|
| HDA-1 AI-designed static procedure beats human design at equal nominal budget | **YES** (+0.0756 A, +0.0589 B; 0 FP) | `HDA1_FINAL_CONFIRMATORY_REPORT.md` |
| AI-designed procedure is more compute-efficient than the human design | **NO** at equal nominal budget; yes for V2 vs AI_SG | `HDA1_COMPUTE_ATTRIBUTION.json` |
| V2 beats AI_SG and human design | **{v.get('V2', 'PENDING')}** | `CAIN_SECOND_ORDER_RSI_RESULTS.json` |
| New computational primitives were invented and verified | **YES — 3 canonical primitives, 2 schemas** | `CAIN_NEW_PRIMITIVE_REGISTRY.json` |
| A previously unreachable task family was unlocked | **YES — `alg_poly_drawdown`** | `CAIN_PRIMITIVE_VALIDATION_RESULTS.json` |
| Second-order RSI (the improver improves itself) | **{v.get('RSI', 'PENDING')}** | `CAIN_SECOND_ORDER_RSI_RESULTS.json` |
| AGI / Level E | **NOT ESTABLISHED** | throughout |

## 1. What this mission actually established

### 1.1 The preliminary +0.043 is superseded

The frozen HDA-1 confirmatory run (30 fresh drand seeds per set, 10 arms, equal
nominal budget) produced **+0.0756** on set A and **+0.0589** on set B, both
above the preregistered SESOI of +0.05. The earlier +0.043 figure is historical
development evidence and is not the confirmation. The full raw rows and the
38-check offline verifier are preserved under `artifacts/hda/`.

### 1.2 The human design is not beaten by cleverness; it is beaten by budget conversion

HDA-1's diagnosis: the human procedure exhausts its candidate stream (500 cap,
280 compositions) before its evaluation budget. Removing the cap (AI_BF) and
allowing sub-goal first stages (AI_SG) converts budget into capability. The win
costs ~1.87x full-ledger compute. Per 1,000 operations the human design remains
more efficient. This is an important negative nuance: the HDA-1 win is **not**
a free lunch.

### 1.3 Component attribution

Fail-fast screening is the dominant human-designed lever. Semantic dedup and
adversarial-screen-first contribute exactly zero on this distribution. The
diagnostic prior mainly saves compute. Memory boost slightly hurts. The
pairwise/higher-order ablation is in `HDA1_COMPONENT_ABLATIONS.json`.

### 1.4 The real capability ceiling is composition depth, not a broad missing-primitive deficit

The exhaustive frontier oracle found **{reach}/40** tasks representable in the
expanded frozen grammar (stage 1 allowed to be any uninvented single-stage
program). Only `alg_poly_drawdown` sits outside, because it needs three stages.
`FIXPOINT_DIST` (BFS distance) was proposed and **rejected as redundant**: the
frozen `FIXPOINT_ITER` already has a `+1` relaxation. This falsifies the
hypothesis that graph distance was a missing primitive.

### 1.5 Two genuinely new mechanisms survived verification

- `DUAL_SCAN`: two coupled sequential registers. Verified on drawdown, running
  range, and longest-above-half-running-max tasks.
- `GENERIC_PIPE`: any single-stage program as stage 2, enabling depth-3
  composition. Verified by unlocking `alg_poly_drawdown`.

Registry: **{len((load('CAIN_NEW_PRIMITIVE_REGISTRY.json') or {}).get('primitives', []))}**
canonical primitives; **{counts.get('verified_instances_found', '?')}** verified
instances found across **{counts.get('targets_run', '?')}** target tasks;
**{counts.get('redundant_schemas_rejected', '?')}** proposal rejected as redundant.

### 1.6 V2 result

Development (12 seeds):

| Arm | Solve | Full ops | Capability/1k ops |
|---|---|---|---|
""" + "\n".join(
        f"| {a} | {s['final_all_solve_rate']:.4f} | {s['full_ops']:.0f} | {s['capability_per_1k_full_ops']:.4f} |"
        for a, s in devs.items()) + f"""

Confirmatory:

- Set A: V2 - AI_SG = {saltA.get('P1_V2_vs_AI_SG', {}).get('mean', 'PENDING')};
  V2 - HUMAN = {saltA.get('P2_V2_vs_HUMAN', {}).get('mean', 'PENDING')};
  full-ops ratio vs AI_SG = {saltA.get('full_ops_ratio_vs_AI_SG', 'PENDING')}.
- Set B: V2 - AI_SG = {saltB.get('P1_V2_vs_AI_SG', {}).get('mean', 'PENDING')};
  V2 - HUMAN = {saltB.get('P2_V2_vs_HUMAN', {}).get('mean', 'PENDING')};
  full-ops ratio vs AI_SG = {saltB.get('full_ops_ratio_vs_AI_SG', 'PENDING')}.
- Verdict: **{v.get('V2', 'PENDING')}**.

V2 wins through a combination of (a) the HDA-1 budget-filled stream,
(b) an inventor phase that supplies compact two-register primitives, and
(c) a verified registry that unlocks one depth-3 task. The failure-guided
reallocation phase was a **null result** and is not claimed.

**Decomposition (salt A, 30 seeds):** AI_SG {ca.get('summary', {}).get('AI_SG', {}).get('final_all_solve_rate', '?')};
V2 without invention {ca.get('summary', {}).get('V2_NO_INVENT', {}).get('final_all_solve_rate', '?')}
(the staged split alone is *worse* than AI_SG); V2 without registry
{ca.get('summary', {}).get('V2_NO_REGISTRY', {}).get('final_all_solve_rate', '?')};
V2 full {ca.get('summary', {}).get('V2_FULL', {}).get('final_all_solve_rate', '?')}.
The invented grammar adds ~+0.07 over no-invention; the registry adds +0.0333
(one task). The adaptive phase adds nothing and is slightly negative
(-0.0033 on both salts). Salt B reproduces the same ordering.

Additional development controls (12 seeds, not confirmatory):
HUMAN with 4x nominal budget solves
{extra.get('summary', {}).get('HUMAN_M4', {}).get('final_all_solve_rate', 'PENDING')}
vs HUMAN 0.8250 — **four-times budget does not help**, confirming stream exhaustion.
The AI procedure on the original capped stream solves
{extra.get('summary', {}).get('AI_FROZEN_STREAM', {}).get('final_all_solve_rate', 'PENDING')}
— budget-filling is the active ingredient. V2 with a weakened diagnostic prior solves
{extra.get('summary', {}).get('V2_NO_DIAG', {}).get('final_all_solve_rate', 'PENDING')}
but uses {extra.get('summary', {}).get('V2_NO_DIAG', {}).get('full_ops', '?')} full ops
vs 29778 for V2_FULL, so the diagnostic prior is a compute-efficiency lever, not a
capability lever.

### 1.7 Second-order RSI

The operational definition used here is narrow and falsifiable: with an
**empty library and no inherited registry**, does the discovery *process*
solve more fresh tier-3/4 probe tasks after recursive meta-improvement of its
own profile than after no improvement or a single improvement?

Result: **{v.get('RSI', 'PENDING')}**.

R1 (RECURSIVE vs FROZEN, SESOI +0.05) and R2 (RECURSIVE vs SINGLE, +0.03) are
the gating tests. If they fail, the correct conclusion is that this mission
produced first-order improvement and automatic meta-search, **not** genuine
second-order RSI. Object-level gains accumulated across generations are not
accepted as evidence of RSI.

Measured detail: the recursive meta-search made **{rsi_adopt}/{rsi_meta_evals}**
adoptions. On salt A it improved empty-library process capability by a small,
non-significant amount (+0.0175, 95% CI -0.003 to +0.038) and beat random
profile drift (+0.08, CI +0.006 to +0.154), but it did **not** reach the
preregistered +0.05 SESOI. The probe is partly saturated and the meta-search can
only select among human/AI-authored levers; it cannot invent a new lever.
Therefore the ceiling is a *headroom and mechanism-space* limitation, not proof
that second-order improvement is impossible. An exploratory from-weak test
(below) probes whether the meta-search can at least discover the already-invented
mechanisms.

The adoption pattern is diagnostic: {rsi_levers}. Many adoptions were triggered
by a one-task (0.1667) difference on a 6-task meta-probe, yet the final 20-task
process gain was only +0.0175. This is **meta-level overfitting / probe noise**,
and it is the proximate reason the second-order claim fails at the preregistered
threshold. A larger independent meta-probe and a mechanism space that can add
new levers (not just tune existing ones) are required.

Exploratory from-weak test ({weak.get('seeds', [])}): starting from a profile with
no invention, no failure guidance and no registry, the meta-search chose only
`diag_prior_strength` and `v2_failure_guided`; it **never** selected
`v2_invent=True` or `use_registry=True`. Final process solve:
FROZEN_WEAK {weak.get('summary', {}).get('FROZEN_WEAK', {}).get('final_process_solve', 'PENDING')},
SINGLE_WEAK {weak.get('summary', {}).get('SINGLE_WEAK', {}).get('final_process_solve', 'PENDING')},
RECURSIVE_WEAK {weak.get('summary', {}).get('RECURSIVE_WEAK', {}).get('final_process_solve', 'PENDING')}.
The recursive gain is +0.017 (6 seeds; not significant). **The meta-process did
not rediscover the AI's own invention mechanism.** This is the strongest negative
result of the mission and the most important target for future work: sparse,
high-value mechanisms need credit assignment that a small probe cannot provide.

### 1.8 Inheritance

Inheritance is verified but narrow: V2_FULL - V2_NO_REGISTRY = +0.0333 on
development seeds, exactly one task (1/30). There is no evidence of broad or
super-linear compounding. Negative transfer, redundancy and regressions are
reported in `CAIN_GENERATIONAL_INHERITANCE_REPORT.md`.

## 2. Compute efficiency (Phase 9)

- V2_FULL uses fewer full-ledger operations than AI_SG while solving more tasks
  (dev: {devs.get('V2_FULL', {}).get('full_ops', '?')} vs
  {devs.get('AI_SG', {}).get('full_ops', '?')}).
- Capability per 1k full ops: V2_FULL
  {devs.get('V2_FULL', {}).get('capability_per_1k_full_ops', '?')} vs AI_SG
  {devs.get('AI_SG', {}).get('capability_per_1k_full_ops', '?')} vs HUMAN
  {devs.get('HUMAN', {}).get('capability_per_1k_full_ops', '?')}.
- No agent counts, task counts or tokens were inflated. All arms share the same
  task draws and nominal budget.

## 3. What was falsified or failed

See `CAIN_FAILURE_REGISTER.json`. Key negative results:

- Graph distance was **not** a missing primitive.
- Pairwise component interactions were mostly zero.
- Adaptive phase reallocation was a null result.
- Online invention without inheritance failed on the depth-3 task.
- V2's HDA-1-style compute advantage is not an efficiency advantage over the
  human design.

## 4. Global limits

- Constructed micro-IR benchmark; same team authored engine, tasks and analysis.
- No independent external replication.
- The inventor is bounded by two designed skeletons; it is not open-ended.
- MCPGATE was not in this offline execution path; fail-closed file/seed/timestamp
  checks were enforced instead.
- AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. LEVEL E: NOT ESTABLISHED.

## 5. Deliverable index

1. `HDA1_FINAL_CONFIRMATORY_REPORT.md`
2. `HDA1_COMPONENT_ABLATIONS.json`
3. `HDA1_COMPUTE_ATTRIBUTION.json`
4. `CAIN_CAPABILITY_FRONTIER.md`
5. `CAIN_UNREACHABLE_TASK_ANALYSIS.json`
6. `CAIN_AUTONOMOUS_PRIMITIVE_INVENTOR/`
7. `CAIN_ADAPTIVE_DISCOVERY_STREAM_V2/`
8. `CAIN_NEW_PRIMITIVE_REGISTRY.json`
9. `CAIN_PRIMITIVE_VALIDATION_RESULTS.json`
10. `CAIN_SECOND_ORDER_RSI_PREREGISTRATION.md`
11. `CAIN_SECOND_ORDER_RSI_RESULTS.json`
12. `CAIN_COMPUTE_MATCHED_COMPARISONS.json`
13. `CAIN_GENERATIONAL_INHERITANCE_REPORT.md`
14. `CAIN_CROSS_DOMAIN_TRANSFER_RESULTS.json`
15. `CAIN_FAILURE_REGISTER.json`
16. `CAIN_REPRODUCTION_PACKAGE/`
17. `CAIN_SECURITY_VERIFICATION_REPORT.md`
18. `CAIN_PUBLIC_RESEARCH_DISCLOSURE.md`
19. `CAIN_FINAL_EVOLUTION_REPORT.md` (this file)
"""
    (OUT / "CAIN_FINAL_EVOLUTION_REPORT.md").write_text(md)
    print("wrote final evolution report", v)


if __name__ == "__main__":
    main()
