# CAIN-42 — RSI Mission Evidence (2026-12-12)

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

> ## HEADLINE
> **CAIN-42 beats the human-designed mechanism at equal nominal budget on two independent fresh drand seed sets, with fewer operations than the previous AI stream and zero false positives.**
>
> - **V2 vs human**: **+0.1389** (set A), **+0.1478** (set B)
> - **V2 vs HDA-1 AI stream**: **+0.0733 / +0.0733**, at **0.70×** the full-ledger compute
> - **Frozen HDA-1 confirmation**: AI-designed **+0.0756 / +0.0589** over human (SESOI +0.05)
> - **Invented mechanisms**: `DUAL_SCAN` (two-register scan) and `GENERIC_PIPE` (depth-3 composition); `FIXPOINT_DIST` rejected as redundant
> - **Second-order RSI**: **NOT SUPPORTED** — preregistered SESOI missed; meta-search overfits small probes and did not rediscover the invention mechanism

This repository is the complete, reproducible evidence bundle for the CAIN-42 RSI mission.
It preserves every failure and null result. Do not quote a number without reading
`CAIN_FAILURE_REGISTER.json` and `CAIN_FINAL_EVOLUTION_REPORT.md`.

## Primary evidence

| Document | What it contains |
|---|---|
| [`CAIN42_RSI_2026-12-12/CAIN_FINAL_EVOLUTION_REPORT.md`](CAIN42_RSI_2026-12-12/CAIN_FINAL_EVOLUTION_REPORT.md) | Full mission report and verdicts |
| [`CAIN42_RSI_2026-12-12/HDA1_FINAL_CONFIRMATORY_REPORT.md`](CAIN42_RSI_2026-12-12/HDA1_FINAL_CONFIRMATORY_REPORT.md) | Frozen HDA-1 confirmation, contamination check, exact numbers |
| [`CAIN42_RSI_2026-12-12/CAIN_SECOND_ORDER_RSI_PREREGISTRATION.md`](CAIN42_RSI_2026-12-12/CAIN_SECOND_ORDER_RSI_PREREGISTRATION.md) | RFC-3161 timestamped preregistration |
| [`CAIN42_RSI_2026-12-12/CAIN_SECOND_ORDER_RSI_RESULTS.json`](CAIN42_RSI_2026-12-12/CAIN_SECOND_ORDER_RSI_RESULTS.json) | Machine-readable V2 + RSI verdicts |
| [`CAIN42_RSI_2026-12-12/CAIN_CAPABILITY_FRONTIER.md`](CAIN42_RSI_2026-12-12/CAIN_CAPABILITY_FRONTIER.md) | Grammar-relative capability frontier |
| [`CAIN42_RSI_2026-12-12/CAIN_NEW_PRIMITIVE_REGISTRY.json`](CAIN42_RSI_2026-12-12/CAIN_NEW_PRIMITIVE_REGISTRY.json) | Verified primitive registry with provenance |
| [`CAIN42_RSI_2026-12-12/CAIN_FAILURE_REGISTER.json`](CAIN42_RSI_2026-12-12/CAIN_FAILURE_REGISTER.json) | Every preserved failure/deletion/null |
| [`CAIN42_RSI_2026-12-12/CAIN_REPRODUCTION_PACKAGE/`](CAIN42_RSI_2026-12-12/CAIN_REPRODUCTION_PACKAGE/) | Environment, verifier, reproduction commands |

## Confirmatory numbers

30 fresh drand seeds per salt. Equal nominal budget (`BASE_EVAL_BUDGET × 6`).
Full ledger charges every evaluation, including fresh-task, final-evaluation and
transfer search.

| Arm | Set A | Set B | Full ops (A) | Capability / 1k ops |
|---|---:|---:|---:|---:|
| Human-designed | 0.8256 | 0.8156 | 22,508 | 0.0367 |
| HDA-1 AI stream (`AI_SG`) | 0.8911 | 0.8900 | 42,977 | 0.0207 |
| **V2 (`V2_FULL`)** | **0.9644** | **0.9633** | **29,904** | **0.0323** |

- **V2 − AI_SG**: +0.0733 (A), +0.0733 (B)
- **V2 − HUMAN**: +0.1389 (A), +0.1478 (B)
- Full-ledger **V2/AI_SG ratio**: 0.696 (A), 0.701 (B)
- **False positives**: 0
- **Verdict**: `V2_BEATS_AI_SG_AND_HUMAN_DESIGN`

## Second-order RSI: the honest negative

Preregistered SESOI: recursive meta-improvement must raise empty-library process
capability by **+0.05** over frozen, and **+0.03** over single-shot.

| Salt | RECURSIVE − FROZEN | RECURSIVE − SINGLE |
|---|---:|---:|
| A | +0.0175 (CI −0.003 to +0.038) | +0.010 |
| B | +0.0200 (CI −0.003 to +0.043) | +0.020 |

**Verdict: `SECOND_ORDER_RSI_NOT_SUPPORTED`.** 46/120 meta-adoptions; many were
triggered by a one-task difference on a 6-task probe. The meta-search did not
rediscover the AI's own invention mechanism. This is preserved as a failure, not
hidden.

## Integrity

- HDA-1 frozen files are byte-identical; `artifacts_hda/` is the untouched frozen evidence.
- RFC-3161 timestamp over the preregistration (Sectigo).
- 38/38 HDA-1 offline checks pass.
- All evidence files hashed in `CAIN42_RSI_2026-12-12/SHA256SUMS.txt`.
- Preregistration SHA-256: `5285b9584b66a5e1f4642d4a84527835c25c973fdf4b565fafc24581e42410fb`
- Evidence commit: `301185a174e3448a8663941c0943701a367917c8`
- Controls/disclosures commit: `2ec3a4371fdd477ed251f5299d0fdb3aa5617ddd`

## Reproduction

**Verify offline (added 18 Dec 2026):**

```bash
git clone https://github.com/cainstudio/cain-42-rsi-mission-2026-12-12 && cd cain-42-rsi-mission-2026-12-12
python3 -I VERIFY.py        # Python 3.10+, openssl; no network; last line: OVERALL: PASS (7/7)
```

It checks the 17 frozen file hashes, the RFC-3161 timestamp, the re-derived drand seeds, the HDA-1 frozen record, and both `SHA256SUMS.txt` lists. Two metadata files differ from their list for recorded reasons (`PUBLICATION_MANIFEST.json`, edited in `a923b9a`; `EVIDENCE_COMMIT.json`, a post-commit addendum); the verifier pins their exact current content and says so. This checks integrity and the recorded statistics; it does not re-run the experiment. `artifacts_hda/` had no hash list; the one inside `VERIFY.py` was made on 18 Dec 2026 and only detects later changes.

The commands below are the original ones. They are kept unchanged, but the last two only work on CAIN's own server: they hard-code `/root/cain-studio-platform` and expect the engine under `cain/` (here it is `code/`). `VERIFY.py` runs their unchanged logic against this repository instead.

```bash
python3 -I code/hda/verify_hda1_offline.py artifacts_hda      # works here
python3 -m cain.rsi42.verify_prereg        # CAIN server only
python3 CAIN42_RSI_2026-12-12/CAIN_REPRODUCTION_PACKAGE/verify_all.py   # CAIN server only
```

`code/ksr81r/verify_ksr81r_offline.py` checks the KSR-81R bundle, which is not in this repository; use [cain-43-independent-reproduction](https://github.com/cainstudio/cain-43-independent-reproduction) (`./VERIFY_QUICK.sh`).

## Scope and limits

- Constructed micro-IR benchmark; the same team authored the engine, tasks and analysis.
- No independent external replication.
- The inventor is bounded by two designed skeletons; not open-ended synthesis.
- `AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. LEVEL E: NOT ESTABLISHED.`

## Links

- Main repository: https://github.com/cainstudio/Cain-42
- Public disclosure: [`CAIN42_PUBLIC_DISCLOSURE_2026-12-12/`](CAIN42_PUBLIC_DISCLOSURE_2026-12-12/)
- Hugging Face dataset: https://huggingface.co/datasets/vicentenoriega/cain42-rsi-2026-12-12
- Hugging Face Space: https://huggingface.co/spaces/vicentenoriega/cain42-rsi
- Checksum notes: [`CHECKSUM_NOTES.md`](CHECKSUM_NOTES.md) explains two files that do not match their checksum list

License: evidence and text CC BY 4.0; code Apache-2.0 unless otherwise noted.
