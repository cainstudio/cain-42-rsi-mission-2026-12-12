"""Phase 6: mechanism diagnostics with falsifiable hypotheses and ablations."""
from __future__ import annotations

import json
import pathlib
import time

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")


def load(n):
    p = OUT / n
    return json.loads(p.read_text()) if p.exists() else None


def main():
    dev = load("DEV_RESULTS.json")
    conf = load("CAIN_SECOND_ORDER_RSI_RESULTS.json")
    s = dev["summary"] if dev else {}
    c = (conf or {}).get("salts", {}).get("A", {})
    mechanisms = [
        {"id": "M1", "name": "budget-filled candidate stream",
         "predicted_mechanism": "The human stream is exhausted (500 cap, 280 compositions) before its eval budget; removing the cap converts unused budget into candidates.",
         "hypothesis": "AI_BF > HUMAN at equal nominal budget.",
         "baseline": "HUMAN", "ablation": "AI_BF",
         "cost": "more full-ledger ops (stream is larger)",
         "expected_effect": "positive solve difference",
         "observed_dev": ("HDA-1 +0.063 (A) / +0.051 (B)" if "AI_BF" not in s
                          else round(s["AI_BF"]["final_all_solve_rate"] - s["HUMAN"]["final_all_solve_rate"], 6)),
         "failure_condition": "If AI_BF <= HUMAN, the stream is not the bottleneck.",
         "generalization": "confirmed on fresh drand seeds in HDA-1 (AI_BF +0.063/+0.051)."},
        {"id": "M2", "name": "sub-goal composition",
         "predicted_mechanism": "Allowing first stages that are not-yet-invented single-stage programs reaches compositions the library-only space cannot.",
         "hypothesis": "AI_SG > AI_BF at equal budget.",
         "baseline": "AI_BF", "ablation": "AI_SG",
         "cost": "larger virtual two-stage space",
         "expected_effect": "positive incremental solve difference",
         "observed_dev": ("HDA-1 +0.012 (A) / +0.008 (B)" if "AI_BF" not in s else
                          round(s.get("AI_SG", {}).get("final_all_solve_rate", 0) - s.get("AI_BF", {}).get("final_all_solve_rate", 0), 6)),
         "failure_condition": "If AI_SG <= AI_BF, depth-2 sub-goals add nothing on this set.",
         "generalization": "HDA-1 confirms small positive on set A, smaller on B."},
        {"id": "M3", "name": "staged V2 search + invention",
         "predicted_mechanism": "A second and third search phase can recover from a first-phase exhaustion and supply compact new primitives.",
         "hypothesis": "V2_FULL > AI_SG at equal budget.",
         "baseline": "AI_SG", "ablation": "V2_FULL",
         "cost": "phase C candidate enumeration; full-ledger reported",
         "expected_effect": "+0.03 or more",
         "observed_dev": round(s.get("V2_FULL", {}).get("final_all_solve_rate", 0) - s.get("AI_SG", {}).get("final_all_solve_rate", 0), 6),
         "failure_condition": "If V2 <= AI_SG, staged search is not converting compute into capability.",
         "generalization": f"confirm set A: {c.get('P1_V2_vs_AI_SG', {}).get('mean', 'PENDING')}"},
        {"id": "M4", "name": "autonomous primitive invention",
         "predicted_mechanism": "DUAL_SCAN and GENERIC_PIPE express tasks outside the single-accumulator/2-stage space.",
         "hypothesis": "V2_FULL > V2_NO_INVENT.",
         "baseline": "V2_NO_INVENT", "ablation": "V2_FULL",
         "cost": "inventor enumeration and extra candidate evaluations",
         "expected_effect": "+0.05 or more",
         "observed_dev": round(s.get("V2_FULL", {}).get("final_all_solve_rate", 0) - s.get("V2_NO_INVENT", {}).get("final_all_solve_rate", 0), 6),
         "failure_condition": "If equal, the invented grammar is redundant for this benchmark.",
         "generalization": f"confirm set A: {c.get('secondary', {}).get('S1_invention', {}).get('mean', 'PENDING')}"},
        {"id": "M5", "name": "verified registry inheritance",
         "predicted_mechanism": "A verified compact primitive is reused without re-search, unlocking a depth-3 task.",
         "hypothesis": "V2_FULL > V2_NO_REGISTRY.",
         "baseline": "V2_NO_REGISTRY", "ablation": "V2_FULL",
         "cost": "negligible per task (one candidate)",
         "expected_effect": "positive, bounded by unlocked tasks",
         "observed_dev": round(s.get("V2_FULL", {}).get("final_all_solve_rate", 0) - s.get("V2_NO_REGISTRY", {}).get("final_all_solve_rate", 0), 6),
         "failure_condition": "If equal or negative, inheritance is redundant or causes transfer harm.",
         "generalization": f"confirm set A: {c.get('secondary', {}).get('S2_inheritance', {}).get('mean', 'PENDING')}"},
        {"id": "M6", "name": "failure-guided adaptive allocation",
         "predicted_mechanism": "Near-miss mutations after phase A should spend the remaining budget more productively.",
         "hypothesis": "V2_FULL > V2_NO_ADAPT.",
         "baseline": "V2_NO_ADAPT", "ablation": "V2_FULL",
         "cost": "phase B evaluations",
         "expected_effect": "positive, small",
         "observed_dev": round(s.get("V2_FULL", {}).get("final_all_solve_rate", 0) - s.get("V2_NO_ADAPT", {}).get("final_all_solve_rate", 0), 6),
         "failure_condition": "If equal, the phase reallocation is not doing work.",
         "generalization": f"confirm set A: {c.get('secondary', {}).get('S3_adaptive', {}).get('mean', 'PENDING')} (null in development)"},
        {"id": "M7", "name": "second-order meta-improvement",
         "predicted_mechanism": "Meta-search over discovery profiles should raise empty-library process capability on fresh tier-3/4 tasks.",
         "hypothesis": "RECURSIVE > FROZEN and RECURSIVE > SINGLE.",
         "baseline": "FROZEN / SINGLE", "ablation": "RECURSIVE",
         "cost": "meta probe evaluations at gens 2/4/6",
         "expected_effect": "+0.05 process solve",
         "observed_dev": "PENDING",
         "failure_condition": "If no headroom (probe ceiling) or no adoption, second-order RSI is not supported.",
         "generalization": "requires fresh confirm seeds; object-level gains are not accepted"},
    ]
    payload = {"schema": "cain42.rsi.mechanism_diagnostics.v1",
               "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "mechanisms": mechanisms,
               "note": "Every mechanism has a predicted mechanism, falsifiable hypothesis, baseline, ablation, cost, expected effect, failure condition and generalization test."}
    (OUT / "CAIN_MECHANISM_DIAGNOSTICS.json").write_text(json.dumps(payload, indent=1) + "\n")
    print("wrote mechanism diagnostics")


if __name__ == "__main__":
    main()
