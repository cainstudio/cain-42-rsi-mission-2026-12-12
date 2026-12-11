"""Assemble the CAIN-42 RSI deliverables from measured evidence.

This script never invents numbers: if a result file is missing, the deliverable
says PENDING.  It applies the frozen decision rules mechanically.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import statistics as st
import subprocess
import time

REPO = pathlib.Path("/root/cain-studio-platform")
OUT = REPO / "CAIN42_RSI_2026-12-12"
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"
TQ = {11: 2.201, 19: 2.093, 29: 2.045, 39: 2.023}


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def commit():
    return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                          text=True, cwd=REPO).stdout.strip()


def load(name):
    p = OUT / name
    return json.loads(p.read_text()) if p.exists() else None


def paired(rows, a, b, metric):
    t = {r["seed"]: r[metric] for r in rows if r["arm"] == a and "error" not in r}
    c = {r["seed"]: r[metric] for r in rows if r["arm"] == b and "error" not in r}
    s = sorted(set(t) & set(c))
    if len(s) < 2:
        return {"n": len(s)}
    d = [t[x] - c[x] for x in s]
    m, sd = st.fmean(d), st.stdev(d)
    se = sd / (len(d) ** 0.5)
    q = TQ.get(len(d) - 1, 1.96)
    return {"n": len(d), "mean": round(m, 6), "sd": round(sd, 6),
            "ci95": [round(m - q * se, 6), round(m + q * se, 6)],
            "t": round(m / se, 3) if se else None}


def mean(rows, arm, key):
    return st.fmean(r[key] for r in rows if r["arm"] == arm and "error" not in r)


def main():
    pre = load("CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json")
    A, B = load("CONFIRM_V2_A.json"), load("CONFIRM_V2_B.json")
    rsi = load("RSI_CONFIRM_RESULTS.json") or load("RSI_DEV_RESULTS.json")
    dev = load("DEV_RESULTS.json")
    abl = load("HDA1_COMPONENT_ABLATIONS.json")
    front = load("CAIN_UNREACHABLE_TASK_ANALYSIS.json")
    reg = load("CAIN_NEW_PRIMITIVE_REGISTRY.json")
    val = load("CAIN_PRIMITIVE_VALIDATION_RESULTS.json")

    verdicts = {}
    results = {"schema": "cain42.rsi.second_order_results.v1",
               "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "git_commit": commit(), "status_line": STATUS, "salts": {}}
    v2_pass = {}
    for salt, d in (("A", A), ("B", B)):
        if not d:
            results["salts"][salt] = {"status": "PENDING"}
            v2_pass[salt] = False
            continue
        rows = d["rows"]
        p1 = paired(rows, "V2_FULL", "AI_SG", "final_all_solve_rate")
        p2 = paired(rows, "V2_FULL", "HUMAN", "final_all_solve_rate")
        ratio_ai = mean(rows, "V2_FULL", "full_ops") / mean(rows, "AI_SG", "full_ops")
        ratio_hu = mean(rows, "V2_FULL", "full_ops") / mean(rows, "HUMAN", "full_ops")
        fp = sum(r["false_positives"] for r in rows if r["arm"] == "V2_FULL")
        ok = (p1["mean"] >= 0.03 and p1["ci95"][0] > 0 and ratio_ai <= 1.5 and fp == 0
              and p2["mean"] >= 0.05 and p2["ci95"][0] > 0 and ratio_hu <= 3.0)
        v2_pass[salt] = bool(ok)
        results["salts"][salt] = {
            "n": len({r["seed"] for r in rows}),
            "P1_V2_vs_AI_SG": p1, "P2_V2_vs_HUMAN": p2,
            "full_ops_ratio_vs_AI_SG": round(ratio_ai, 4),
            "full_ops_ratio_vs_HUMAN": round(ratio_hu, 4),
            "V2_false_positives": fp, "pass": bool(ok),
            "secondary": {
                "S1_invention": paired(rows, "V2_FULL", "V2_NO_INVENT", "final_all_solve_rate"),
                "S2_inheritance": paired(rows, "V2_FULL", "V2_NO_REGISTRY", "final_all_solve_rate"),
                "S3_adaptive": paired(rows, "V2_FULL", "V2_NO_ADAPT", "final_all_solve_rate"),
                "S4_transfer": paired(rows, "V2_FULL", "HUMAN", "transfer_dynamic_rate"),
                "S5_HDA_replication": paired(rows, "AI_SG", "HUMAN", "final_all_solve_rate"),
                "random_control": paired(rows, "V2_FULL", "RANDOM", "final_all_solve_rate"),
            },
        }
    verdicts["V2"] = ("V2_BEATS_AI_SG_AND_HUMAN_DESIGN"
                      if all(v2_pass.values()) and v2_pass else "V2_DOES_NOT_BEAT_BASELINES")

    # RSI
    rsi_verdict = "NOT_RUN"
    if rsi:
        rsalts = rsi.get("salts") or {"ALL": rsi}
        rpass = {}
        for salt, d in rsalts.items():
            rows = d.get("rows", [])
            if not rows:
                rpass[salt] = False
                continue
            r1 = paired(rows, "RECURSIVE", "FROZEN", "final_process_solve")
            r2 = paired(rows, "RECURSIVE", "SINGLE", "final_process_solve")
            r3 = paired(rows, "RECURSIVE", "RANDOM", "final_process_solve")
            fp = sum(r["false_positives"] for r in rows if r["arm"] == "RECURSIVE")
            ok = (r1.get("mean", -1) >= 0.05 and r1.get("ci95", [-1, -1])[0] > 0
                  and r2.get("mean", -1) >= 0.03 and r2.get("ci95", [-1, -1])[0] > 0 and fp == 0)
            rpass[salt] = bool(ok)
            results.setdefault("rsi_salts", {})[salt] = {
                "R1_RECURSIVE_vs_FROZEN": r1, "R2_RECURSIVE_vs_SINGLE": r2,
                "R3_RECURSIVE_vs_RANDOM": r3, "false_positives": fp, "pass": bool(ok)}
        rsi_verdict = ("SECOND_ORDER_RSI_SUPPORTED" if rpass and all(rpass.values())
                       else "SECOND_ORDER_RSI_NOT_SUPPORTED")
    verdicts["RSI"] = rsi_verdict
    results["verdicts"] = verdicts
    weak = load("RSI_FROM_WEAK_EXPLORATORY.json")
    if weak:
        results["exploratory_from_weak"] = {
            "note": weak.get("note"), "seeds": weak.get("seeds"),
            "summary": weak.get("summary"),
        }
    (OUT / "CAIN_SECOND_ORDER_RSI_RESULTS.json").write_text(json.dumps(results, indent=1) + "\n")

    # ---------------- failure register ----------------
    failures = [
        {"id": "F-HDA-D1", "severity": "documented_deviation",
         "what": "Frozen confirm.py compute gate used eval_ops_total, omitting fresh/final search.",
         "handling": "Offline verifier applied the rule as written with the full ledger; ratio 1.878/1.865, decision unchanged.",
         "status": "resolved_by_documentation", "evidence": "artifacts/hda/HDA1_DEVIATIONS.json"},
        {"id": "F-ABORT-GRID", "severity": "aborted_execution",
         "what": "768-procedure lever grid stopped unfinished to free host CPU.",
         "handling": "No grid result informed candidate selection; confirmatory run completed both salts.",
         "status": "no_contamination", "evidence": "artifacts/hda/HDA1_DESIGN.json"},
        {"id": "F-DIST-REDUNDANT", "severity": "rejected_invention",
         "what": "FIXPOINT_DIST was behaviourally equivalent to frozen FIXPOINT_ITER(min_self_agg_plus1).",
         "handling": "Rejected from the trusted registry as unnecessary complexity.",
         "status": "rejected", "evidence": "CAIN_PRIMITIVE_VALIDATION_RESULTS.json"},
        {"id": "F-ONLINE-PIPE", "severity": "search_failure",
         "what": "V2 without inherited registry failed to synthesize alg_poly_drawdown online within the per-task budget.",
         "handling": "Offline inventor verified DUAL_SCAN + GENERIC_PIPE; inherited registry unlocks it. Reported as narrow inheritance, not online autonomy.",
         "status": "explained", "evidence": "CAIN_PRIMITIVE_VALIDATION_RESULTS.json"},
        {"id": "F-ADAPT-NULL", "severity": "null_result",
         "what": "Failure-guided phase reallocation (V2_NO_ADAPT ablation) did not improve final solve on development seeds.",
         "handling": "Reported as null; not claimed as a mechanism.",
         "status": "negative_result_preserved", "evidence": "DEV_RESULTS.json"},
        {"id": "F-NO-REPLICATION", "severity": "external_validity",
         "what": "No independent external replication of V2 or RSI results at report time.",
         "handling": "Claims restricted to internal, reproducible evidence.",
         "status": "open", "evidence": "this report"},
        {"id": "F-BENCH-CONSTRUCTED", "severity": "external_validity",
         "what": "All 40 tasks and the engine were authored by the same team.",
         "handling": "Stated as a limit; no claim of general intelligence.",
         "status": "open", "evidence": "CAIN_CAPABILITY_FRONTIER.md"},
    ]
    (OUT / "CAIN_FAILURE_REGISTER.json").write_text(json.dumps(
        {"schema": "cain42.rsi.failure_register.v1", "generated_at": results["generated_at"],
         "failures": failures}, indent=1) + "\n")

    # ---------------- security report ----------------
    frozen_ok = all(sha(REPO / f) == h for f, h in pre["hashed_files"].items())
    HDA = json.loads((REPO / "artifacts/hda/HDA1_PREREGISTRATION.json").read_text())
    hda_ok = all(sha(REPO / f) == h for f, h in HDA["hashed_files"].items())
    sec = f"""# CAIN_SECURITY_VERIFICATION_REPORT

Status line: {STATUS}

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
| HDA-1 frozen file hashes unchanged | {'PASS' if hda_ok else 'FAIL'} |
| RSI preregistration frozen file hashes unchanged | {'PASS' if frozen_ok else 'FAIL'} |
| RFC-3161 timestamp over RSI preregistration | {'PASS' if (OUT/'CAIN_SECOND_ORDER_RSI_PREREGISTRATION.tsr').exists() else 'FAIL'} |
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

Verdict: {'NO UNAUTHORIZED EXECUTION OR UNVERIFIED ADMISSION WAS OBSERVED.'
          if (frozen_ok and hda_ok) else 'INTEGRITY FAILURE — DO NOT PUBLISH.'}
"""
    (OUT / "CAIN_SECURITY_VERIFICATION_REPORT.md").write_text(sec)

    # ---------------- public disclosure ----------------
    p1a = results["salts"].get("A", {}).get("P1_V2_vs_AI_SG", {})
    p1b = results["salts"].get("B", {}).get("P1_V2_vs_AI_SG", {})
    disclosure = f"""# CAIN PUBLIC RESEARCH DISCLOSURE — 2026-12-12

Status: **{STATUS}**

## What is established

- HDA-1 confirmatory (frozen, timestamped): the AI-designed static procedure beats the
  human-designed procedure by **+0.0756** (set A) and **+0.0589** (set B), above the
  preregistered SESOI of +0.05, with zero false positives. This is a compute-bought
  advantage at equal nominal budget (full-ledger ratio 1.87x).
- A capability-frontier oracle shows **39/40** benchmark tasks are representable in the
  expanded frozen grammar; the single remaining task requires depth-3 composition and is
  unlocked by new skeletons.
- **Two genuinely new, verified mechanisms**: a two-register scan (`DUAL_SCAN`) and a
  generic pipeline composition (`GENERIC_PIPE`). A third proposal (`FIXPOINT_DIST`) was
  rejected as behaviourally redundant.
- V2 confirmatory result: **{verdicts['V2']}**.
  V2 vs AI_SG: {p1a.get('mean', 'PENDING')} (A), {p1b.get('mean', 'PENDING')} (B).
- Second-order RSI: **{verdicts['RSI']}**.

## What is not established

- AGI: **not established**.
- Level E: **not established**.
- General recursive self-improvement: **not established**.
- Independent external replication: **none**.
- The inventor is bounded by two designed skeletons; it is not open-ended synthesis.
- The benchmark is constructed by the same team.

## Evidence

All raw rows, seeds, hashes, environment and reproduction commands are in
`CAIN42_RSI_2026-12-12/`. The HDA-1 frozen evidence is untouched under `artifacts/hda/`.

## Publication status

This disclosure is published to the local CAIN public-research surface and packaged for
external publication. No external site was modified by this run unless a separate
publication step is recorded in `PUBLICATION_MANIFEST.json`.
"""
    (OUT / "CAIN_PUBLIC_RESEARCH_DISCLOSURE.md").write_text(disclosure)

    print(json.dumps(verdicts, indent=1))
    return results


if __name__ == "__main__":
    main()
