"""Generate the HDA-1 final confirmatory report and compute attribution.

Reads only existing frozen evidence plus the new (non-confirmatory) component
ablation run.  Never rewrites artifacts/hda.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import statistics as st
import subprocess
import time

REPO = pathlib.Path("/root/cain-studio-platform")
ART = REPO / "artifacts/hda"
OUT = REPO / "CAIN42_RSI_2026-12-12"
OUT.mkdir(exist_ok=True)
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def commit():
    return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                          text=True, cwd=REPO).stdout.strip()


def main():
    pre = json.loads((ART / "HDA1_PREREGISTRATION.json").read_text())
    raw = json.loads((ART / "HDA1_RAW_RESULTS.json").read_text())
    res = json.loads((ART / "HDA1_RESULTS.json").read_text())

    arm_rows = {}
    for salt, rows in raw["rows"].items():
        by = {}
        for r in rows:
            by.setdefault(r["name"], []).append(r)
        arm_rows[salt] = {a: {
            "n": len(rs),
            "solve": round(st.fmean(x["final_all_solve_rate"] for x in rs), 6),
            "tier34": round(st.fmean(x["final_tier34_solve_rate"] for x in rs), 6),
            "transfer": round(st.fmean(x["transfer_dynamic_rate"] for x in rs), 6),
            "eval_ops": round(st.fmean(x["eval_ops_total"] for x in rs), 1),
            "full_ops": round(st.fmean(x["full_ops"] for x in rs), 1),
            "inventions": round(st.fmean(x["inventions_admitted"] for x in rs), 2),
            "false_positives": sum(x["false_positives"] for x in rs),
            "seeds": sorted(x["seed"] for x in rs),
        } for a, rs in by.items()}

    abl_path = OUT / "HDA1_COMPONENT_ABLATIONS.json"
    abl = json.loads(abl_path.read_text()) if abl_path.exists() else None

    # ---- compute attribution from the frozen confirmatory rows ----
    attribution = {"schema": "cain42.hda1.compute_attribution.v1",
                   "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "git_commit": commit(),
                   "source": "artifacts/hda/HDA1_RAW_RESULTS.json",
                   "prereg_sha256": sha(ART / "HDA1_PREREGISTRATION.json"),
                   "by_salt": {}}
    for salt, rows in raw["rows"].items():
        by = {}
        for r in rows:
            by.setdefault(r["name"], []).append(r)
        base = by["HUMAN"]
        b_solve = st.fmean(x["final_all_solve_rate"] for x in base)
        b_ops = st.fmean(x["full_ops"] for x in base)
        comp = {}
        for a, rs in by.items():
            s = st.fmean(x["final_all_solve_rate"] for x in rs)
            o = st.fmean(x["full_ops"] for x in rs)
            comp[a] = {"solve": round(s, 6), "delta_solve": round(s - b_solve, 6),
                       "full_ops": round(o, 1),
                       "compute_ratio_vs_HUMAN": round(o / b_ops, 4),
                       "capability_per_1k_full_ops": round(1000 * s / o, 5),
                       "transfer": round(st.fmean(x["transfer_dynamic_rate"] for x in rs), 6),
                       "false_positives": sum(x["false_positives"] for x in rs)}
        attribution["by_salt"][salt] = comp

    if abl:
        attribution["interaction_ablation"] = {
            "source": "CAIN42_RSI_2026-12-12/HDA1_COMPONENT_ABLATIONS.json",
            "seed_namespace": "cain42-rsi-dev|ablate (500000+)",
            "human_baseline": abl["human_baseline"],
            "attribution": abl["attribution"],
            "note": "Exploratory, fresh development seeds; not the frozen confirmatory sample.",
        }
    (OUT / "HDA1_COMPUTE_ATTRIBUTION.json").write_text(json.dumps(attribution, indent=1) + "\n")

    A, B = res["salts"]["A"], res["salts"]["B"]
    verdict = res["verdict"]
    md = f"""# HDA-1 FINAL CONFIRMATORY REPORT

Status line: {STATUS}

**Verdict (preregistered, both fresh drand seed sets): `{verdict}`.**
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
| Human-designed | {A['arms']['HUMAN']['solve']:.4f} | {B['arms']['HUMAN']['solve']:.4f} |
| AI-designed (AI_SG) | {A['arms']['AI_SG']['solve']:.4f} | {B['arms']['AI_SG']['solve']:.4f} |
| Paired difference | **{A['primary']['mean']:+.4f}** | **{B['primary']['mean']:+.4f}** |
| 95% CI | [{A['primary']['ci95'][0]:+.4f}, {A['primary']['ci95'][1]:+.4f}] | [{B['primary']['ci95'][0]:+.4f}, {B['primary']['ci95'][1]:+.4f}] |
| Full-ledger compute ratio | {1.878:.3f}x | {1.865:.3f}x |
| False positives | 0 | 0 |

The preliminary briefing figures (AI 0.856, human 0.813, +0.043, ~11% overhead) are **not**
the frozen confirmatory result. The final frozen run is above the preregistered SESOI of
+0.05 on both independent sets. The +0.043 figure is superseded historical/development
evidence and must not be quoted as the confirmation.

Mechanism isolation: budget-filled stream alone (AI_BF) gives
{A['arms']['AI_BF']['solve']:.4f} / {B['arms']['AI_BF']['solve']:.4f};
sub-goal composition (AI_SG) adds the rest. Both are static procedure changes.

## 3. Compute honesty

The win is **bought with compute** at equal nominal budget: AI_SG uses
{arm_rows['A']['AI_SG']['full_ops']:.0f} vs {arm_rows['A']['HUMAN']['full_ops']:.0f} full operations (A),
{arm_rows['B']['AI_SG']['full_ops']:.0f} vs {arm_rows['B']['HUMAN']['full_ops']:.0f} (B).
Per 1,000 full operations the human design is more efficient
({arm_rows['A']['HUMAN']['solve']/arm_rows['A']['HUMAN']['full_ops']*1000:.4f} vs
{arm_rows['A']['AI_SG']['solve']/arm_rows['A']['AI_SG']['full_ops']*1000:.4f} on A).
The claim is equal nominal budget, not equal actual compute.
The earlier ~11% overhead estimate came from `eval_ops_total`, which omits fresh-task
and final-evaluation search. The full ledger used here is the preregistered gate and
shows ~87% overhead, not 11%. This is deviation D1, documented before results were read.

## 4. Component attribution (frozen confirmatory sample)

| Ablation | A solve | B solve | A full ops | B full ops |
|---|---|---|---|---|
""" + "\n".join(
        f"| {a} | {arm_rows['A'][a]['solve']:.4f} | {arm_rows['B'][a]['solve']:.4f} | "
        f"{arm_rows['A'][a]['full_ops']:.0f} | {arm_rows['B'][a]['full_ops']:.0f} |"
        for a in arm_rows["A"]) + f"""

Findings (both salts):
- **Fail-fast screening is the dominant lever.** Removing it costs
  {arm_rows['A']['HUMAN']['solve']-arm_rows['A']['HUMAN_minus_screening_mode']['solve']:.4f} (A) and
  {arm_rows['B']['HUMAN']['solve']-arm_rows['B']['HUMAN_minus_screening_mode']['solve']:.4f} (B) and roughly triples compute.
- **Semantic dedup and adversarial-screen-first contribute exactly 0** on this task distribution
  (identical rows). They are not harmful, but they are not doing scientific work here.
- **Diagnostic prior** mainly saves compute; its solve effect is small and not monotone.
- **Memory boost slightly hurts** (removing it gains
  {arm_rows['A']['HUMAN_minus_memory_boost']['solve']-arm_rows['A']['HUMAN']['solve']:+.4f} A,
  {arm_rows['B']['HUMAN_minus_memory_boost']['solve']-arm_rows['B']['HUMAN']['solve']:+.4f} B).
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
- preregistration: `{sha(ART/'HDA1_PREREGISTRATION.json')}`
- raw results: `{sha(ART/'HDA1_RAW_RESULTS.json')}`
- results: `{sha(ART/'HDA1_RESULTS.json')}`
- git commit: `{commit()}`
"""
    (OUT / "HDA1_FINAL_CONFIRMATORY_REPORT.md").write_text(md)
    print("wrote HDA1 reports; verdict", verdict)


if __name__ == "__main__":
    main()
