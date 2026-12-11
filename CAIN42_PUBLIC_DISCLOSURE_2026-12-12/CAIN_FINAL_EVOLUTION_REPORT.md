# CAIN_FINAL_EVOLUTION_REPORT — CAIN-42 RSI Mission

Status line: **AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

Generated: 2026-12-11T23:09:36Z

## 0. Executive verdict

| Claim | Verdict | Evidence |
|---|---|---|
| HDA-1 AI-designed static procedure beats human design at equal nominal budget | **YES** (+0.0756 A, +0.0589 B; 0 FP) | `HDA1_FINAL_CONFIRMATORY_REPORT.md` |
| AI-designed procedure is more compute-efficient than the human design | **NO** at equal nominal budget; yes for V2 vs AI_SG | `HDA1_COMPUTE_ATTRIBUTION.json` |
| V2 beats AI_SG and human design | **V2_BEATS_AI_SG_AND_HUMAN_DESIGN** | `CAIN_SECOND_ORDER_RSI_RESULTS.json` |
| New computational primitives were invented and verified | **YES — 3 canonical primitives, 2 schemas** | `CAIN_NEW_PRIMITIVE_REGISTRY.json` |
| A previously unreachable task family was unlocked | **YES — `alg_poly_drawdown`** | `CAIN_PRIMITIVE_VALIDATION_RESULTS.json` |
| Second-order RSI (the improver improves itself) | **SECOND_ORDER_RSI_NOT_SUPPORTED** | `CAIN_SECOND_ORDER_RSI_RESULTS.json` |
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

The exhaustive frontier oracle found **39/40** tasks representable in the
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

Registry: **3**
canonical primitives; **13** verified
instances found across **10** target tasks;
**1** proposal rejected as redundant.

### 1.6 V2 result

Development (12 seeds):

| Arm | Solve | Full ops | Capability/1k ops |
|---|---|---|---|
| HUMAN | 0.8250 | 22217 | 0.0371 |
| AI_SG | 0.8972 | 39877 | 0.0225 |
| V2_FULL | 0.9639 | 29778 | 0.0324 |
| V2_NO_INVENT | 0.8611 | 30951 | 0.0278 |
| V2_NO_ADAPT | 0.9667 | 34934 | 0.0277 |
| V2_NO_REGISTRY | 0.9306 | 31188 | 0.0298 |
| RANDOM | 0.8889 | 38603 | 0.0230 |

Confirmatory:

- Set A: V2 - AI_SG = 0.073333;
  V2 - HUMAN = 0.138889;
  full-ops ratio vs AI_SG = 0.6958.
- Set B: V2 - AI_SG = 0.073333;
  V2 - HUMAN = 0.147778;
  full-ops ratio vs AI_SG = 0.7009.
- Verdict: **V2_BEATS_AI_SG_AND_HUMAN_DESIGN**.

V2 wins through a combination of (a) the HDA-1 budget-filled stream,
(b) an inventor phase that supplies compact two-register primitives, and
(c) a verified registry that unlocks one depth-3 task. The failure-guided
reallocation phase was a **null result** and is not claimed.

**Decomposition (salt A, 30 seeds):** AI_SG 0.891111;
V2 without invention 0.862222
(the staged split alone is *worse* than AI_SG); V2 without registry
0.931111;
V2 full 0.964444.
The invented grammar adds ~+0.07 over no-invention; the registry adds +0.0333
(one task). The adaptive phase adds nothing and is slightly negative
(-0.0033 on both salts). Salt B reproduces the same ordering.

Additional development controls (12 seeds, not confirmatory):
HUMAN with 4x nominal budget solves
0.819444
vs HUMAN 0.8250 — **four-times budget does not help**, confirming stream exhaustion.
The AI procedure on the original capped stream solves
0.822222
— budget-filling is the active ingredient. V2 with a weakened diagnostic prior solves
0.966667
but uses 36884.2 full ops
vs 29778 for V2_FULL, so the diagnostic prior is a compute-efficiency lever, not a
capability lever.

### 1.7 Second-order RSI

The operational definition used here is narrow and falsifiable: with an
**empty library and no inherited registry**, does the discovery *process*
solve more fresh tier-3/4 probe tasks after recursive meta-improvement of its
own profile than after no improvement or a single improvement?

Result: **SECOND_ORDER_RSI_NOT_SUPPORTED**.

R1 (RECURSIVE vs FROZEN, SESOI +0.05) and R2 (RECURSIVE vs SINGLE, +0.03) are
the gating tests. If they fail, the correct conclusion is that this mission
produced first-order improvement and automatic meta-search, **not** genuine
second-order RSI. Object-level gains accumulated across generations are not
accepted as evidence of RSI.

Measured detail: the recursive meta-search made **46/120**
adoptions. On salt A it improved empty-library process capability by a small,
non-significant amount (+0.0175, 95% CI -0.003 to +0.038) and beat random
profile drift (+0.08, CI +0.006 to +0.154), but it did **not** reach the
preregistered +0.05 SESOI. The probe is partly saturated and the meta-search can
only select among human/AI-authored levers; it cannot invent a new lever.
Therefore the ceiling is a *headroom and mechanism-space* limitation, not proof
that second-order improvement is impossible. An exploratory from-weak test
(below) probes whether the meta-search can at least discover the already-invented
mechanisms.

The adoption pattern is diagnostic: {'v2_failure_guided': 19, 'v2_phase_a': 16, 'virt_k': 8, 'diag_prior_strength': 3}. Many adoptions were triggered
by a one-task (0.1667) difference on a 6-task meta-probe, yet the final 20-task
process gain was only +0.0175. This is **meta-level overfitting / probe noise**,
and it is the proximate reason the second-order claim fails at the preregistered
threshold. A larger independent meta-probe and a mechanism space that can add
new levers (not just tune existing ones) are required.

Exploratory from-weak test ([550679, 609532, 591721, 580653, 586708, 588366]): starting from a profile with
no invention, no failure guidance and no registry, the meta-search chose only
`diag_prior_strength` and `v2_failure_guided`; it **never** selected
`v2_invent=True` or `use_registry=True`. Final process solve:
FROZEN_WEAK 0.5583,
SINGLE_WEAK 0.5583,
RECURSIVE_WEAK 0.575.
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
  (dev: 29778.3 vs
  39877.0).
- Capability per 1k full ops: V2_FULL
  0.03237 vs AI_SG
  0.0225 vs HUMAN
  0.03713.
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
