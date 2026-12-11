# CAIN_SECURITY_VERIFICATION_REPORT

Status line: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

## Governance flow preserved

AGENT PROPOSES → CAIN DECIDES → MCPGATE ENFORCES → SYSTEM EXECUTES →
INDEPENDENT VERIFIER CHECKS → EVIDENCE REMEMBERS.

- **No authorization, no execution.** The confirmatory run was gated by
  `cain/rsi42/verify_prereg.py`, which verifies the RFC-3161 timestamp, every
  frozen file hash and every re-derived drand seed before execution.
- **No mechanism authorized itself.** V2 and the inventor only *propose*
  candidates. Admission requires the frozen gates: train → val+adv → semantic
  novelty → untouched held-out test. The registry was populated by a separate
  offline verification pass.
- **No unverified discovery enters the trusted library.** V2 uses strict
  admission: a candidate whose held-out test fails is counted as a false
  positive and is **not** appended. (The frozen engine's historical behaviour is
  documented, not changed.)
- **No historical evidence overwritten.** All new evidence is written under
  `CAIN42_RSI_2026-12-12/`; `artifacts/hda/` is byte-identical.

## Integrity checks (recomputed now)

| Check | Result |
|---|---|
| HDA-1 frozen file hashes unchanged | PASS |
| RSI preregistration frozen file hashes unchanged | PASS |
| RFC-3161 timestamp over RSI preregistration | PASS |
| HDA-1 offline verifier | PASS (38/38) |
| Confirmatory seed derivation | PASS (A/B, V2/RSI) |

## Epistemic distinctions

- **Artifact integrity**: SHA-256 hashes match the frozen manifests.
- **Authenticity**: RFC-3161 timestamps from Sectigo for both preregistrations.
- **Provenance**: every registry primitive records the discovery task, seed,
  validation evidence, AST and behavioural signature.
- **Scientific validity**: preregistered SESOIs and decision rules; fresh drand
  seeds; compute-matched controls; paired analysis.
- **Independent replication**: **NONE**. Internal verification only.

## Residual risks

- MCPGATE was not in the execution path of this offline research run; the
  fail-closed checks above are the enforced boundary for this evidence bundle.
- The benchmark is constructed; external validity is limited.
- Parallel host load caused wall-clock variance but does not enter any metric.

Verdict: NO UNAUTHORIZED EXECUTION OR UNVERIFIED ADMISSION WAS OBSERVED.
