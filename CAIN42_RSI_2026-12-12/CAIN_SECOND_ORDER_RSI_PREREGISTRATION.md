# CAIN_SECOND_ORDER_RSI_PREREGISTRATION

Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

Frozen at: 2026-12-11T21:47:00Z  
Drand rounds: A=6719818  B=6719819  
Timestamp authority: https://timestamp.sectigo.com  
Preregistration SHA-256: `5285b9584b66a5e1f4642d4a84527835c25c973fdf4b565fafc24581e42410fb`

## Primary (V2)

- P1: V2_FULL vs AI_SG on `final_all_solve_rate`, SESOI +0.03, 30 seeds/salt, both salts.
- P2: V2_FULL vs HUMAN, SESOI +0.05, both salts.
- Compute gate: full-ledger V2/AI_SG ratio <= 1.5; V2/HUMAN <= 3.0; zero false positives.

## Primary (second-order RSI)

- R1: RECURSIVE vs FROZEN on `final_process_solve` (empty-library, fresh probe tasks), SESOI +0.05.
- R2: RECURSIVE vs SINGLE, SESOI +0.03. Both salts required.
- If R1/R2 fail, no second-order RSI claim is made regardless of object-level gains.

## Development disclosure

All development used seeds in the `cain42-rsi-dev` namespace (500000-590000). The confirmatory seeds above were drawn from drand after development ended.

## Integrity

Every hashed file is required to match at run time; the runner refuses otherwise. This file is RFC-3161 timestamped.
