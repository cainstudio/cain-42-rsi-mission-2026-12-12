# HDA-1 FINAL CONFIRMATORY REPORT

Status line: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

**Verdict (preregistered, both fresh drand seed sets): `AI_DESIGN_BEATS_HUMAN_DESIGN`.**
Internal, locally re-verified result. The challenger was designed by Claude (an AI model);
no CAIN component improved itself. This is **not** evidence of recursive self-improvement.

## 1. Execution state and contamination check

- The frozen study is `artifacts/hda/`. It was **not** modified by this mission.
- The RFC-3161 timestamp on `HDA1_PREREGISTRATION.json` verifies (`Sectigo`).
- All eight frozen hashes match the preregistration (recomputed now).
- Raw rows are bound to the preregistration hash; every (arm, seed) is present exactly once.
- `python3 -I cain/hda/verify_hda1_offline.py artifacts/hda` returns **38/38 PASS**.
- The failed/aborted 768-procedure lever grid left no partial result in the analysis and is
  recorded in `HDA1_DESIGN.json`; it did not interrupt the confirmatory run. The confirmatory
  run completed both salts (log: salt A 283 s, salt B 570 s).
- No seed was dropped; no optional stopping; no exclusion.

## 2. Exact confirmatory result (30 fresh seeds per set, equal nominal budget, multiplier 6)

| | Seed set A | Seed set B |
|---|---|---|
| Human-designed | 0.8211 | 0.8322 |
| AI-designed (AI_SG) | 0.8967 | 0.8911 |
| Paired difference | **+0.0756** | **+0.0589** |
| 95% CI | [+0.0634, +0.0878] | [+0.0459, +0.0718] |
| Full-ledger compute ratio | 1.878x | 1.865x |
| False positives | 0 | 0 |

The preliminary briefing figures (AI 0.856, human 0.813, +0.043, ~11% overhead) are **not**
the frozen confirmatory result. The final frozen run is above the preregistered SESOI of
+0.05 on both independent sets. The +0.043 figure is superseded historical/development
evidence and must not be quoted as the confirmation.

Mechanism isolation: budget-filled stream alone (AI_BF) gives
0.8844 / 0.8833;
sub-goal composition (AI_SG) adds the rest. Both are static procedure changes.

## 3. Compute honesty

The win is **bought with compute** at equal nominal budget: AI_SG uses
40580 vs 21608 full operations (A),
41220 vs 22105 (B).
Per 1,000 full operations the human design is more efficient
(0.0380 vs
0.0221 on A).
The claim is equal nominal budget, not equal actual compute.
The earlier ~11% overhead estimate came from `eval_ops_total`, which omits fresh-task
and final-evaluation search. The full ledger used here is the preregistered gate and
shows ~87% overhead, not 11%. This is deviation D1, documented before results were read.

## 4. Component attribution (frozen confirmatory sample)

| Ablation | A solve | B solve | A full ops | B full ops |
|---|---|---|---|---|
| HUMAN | 0.8211 | 0.8322 | 21608 | 22105 |
| AI_SG | 0.8967 | 0.8911 | 40580 | 41220 |
| AI_BF | 0.8844 | 0.8833 | 27882 | 29289 |
| DEFAULT | 0.7800 | 0.7856 | 95760 | 96334 |
| HUMAN_minus_screening_mode | 0.7944 | 0.7944 | 70338 | 72576 |
| HUMAN_minus_dedup_semantics | 0.8211 | 0.8322 | 21608 | 22105 |
| HUMAN_minus_diag_prior_strength | 0.8167 | 0.8267 | 26675 | 27010 |
| HUMAN_minus_memory_boost | 0.8289 | 0.8378 | 21818 | 22092 |
| HUMAN_minus_compose_budget_frac | 0.8222 | 0.8256 | 21339 | 21804 |
| HUMAN_minus_adv_screen_first | 0.8211 | 0.8322 | 21601 | 22099 |

Findings (both salts):
- **Fail-fast screening is the dominant lever.** Removing it costs
  0.0267 (A) and
  0.0378 (B) and roughly triples compute.
- **Semantic dedup and adversarial-screen-first contribute exactly 0** on this task distribution
  (identical rows). They are not harmful, but they are not doing scientific work here.
- **Diagnostic prior** mainly saves compute; its solve effect is small and not monotone.
- **Memory boost slightly hurts** (removing it gains
  +0.0078 A,
  +0.0056 B).
- The four-component pairwise/higher-order ablation on fresh development seeds is in
  `HDA1_COMPONENT_ABLATIONS.json`; it is exploratory and is not used for the confirmatory claim.

## 5. Why the AI design wins

Diagnosis on development seeds: the human design is **stream-exhausted, not budget-bound**
(500-candidate cap, 280 sampled compositions). It cannot convert a larger budget into
capability, which is why human x4 did nothing. The AI design removes the cap and permits
sub-goal first stages. This is a better static search-allocation rule, not autonomous
self-improvement.

## 6. Limits

- Constructed micro-IR benchmark; same team wrote engine, tasks and analysis.
- Zero independent replications at the time of this report; external review absent.
- Candidate selected as best of ~8 on development seeds; fresh seeds address selection bias.
- Deviation D1 (compute-ratio ledger) is documented and does not change the decision.
- `AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. LEVEL E: NOT ESTABLISHED.`

## 7. Reproduction

```
python3 -I cain/hda/verify_hda1_offline.py artifacts/hda
python3 -m cain.rsi42.make_hda1_reports
```

SHA-256 of this report's inputs:
- preregistration: `9bb37913dc7330d7c60b8108318cf4308dbf97a66d157bf35478a292a4cf06d6`
- raw results: `7bd0b6cdf97881a30f18e51b42eca4945b1d4b403c0766c57e8e6e78c8a69018`
- results: `71d00f6cef248a0e7ec96e51da8bf1fd2d15a3ceeb240b7047631ddc972f0e55`
- git commit: `47ea0276ef8426555bdf29d5b53afa3f79bb1edd`
