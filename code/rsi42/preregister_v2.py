"""Freeze the CAIN-42 RSI confirmatory preregistration BEFORE any confirmatory run.

Two independent drand rounds are drawn after all development runs.  The
preregistration fixes arms, hypotheses, SESOIs, sample sizes, decision rules,
stopping rules, seed derivation, code hashes and registry hash, and is
RFC-3161 timestamped.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys
import time
import urllib.request

REPO = pathlib.Path("/root/cain-studio-platform")
OUT = REPO / "CAIN42_RSI_2026-12-12"
PRE = OUT / "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json"
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"

HASHED = [
    "cain/ksr81r/engine.py", "cain/ksr81r/meta.py", "cain/ksr81r/diagnosis.py",
    "cain/ksr81r/micro_ir.py", "cain/ksr81r/domains.py", "cain/hda/mechanisms.py",
    "cain/rsi42/__init__.py", "cain/rsi42/ext_ir.py", "cain/rsi42/cache.py",
    "cain/rsi42/frontier.py", "cain/rsi42/inventor.py", "cain/rsi42/stream_v2.py",
    "cain/rsi42/experiment.py", "cain/rsi42/run_experiment.py",
    "cain/rsi42/analyze_v2.py", "cain/rsi42/rsi_loop.py",
    "CAIN42_RSI_2026-12-12/CAIN_NEW_PRIMITIVE_REGISTRY.json",
]


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def drand(latest: bool = True) -> dict:
    u = "https://api.drand.sh/public/latest" if latest else ""
    with urllib.request.urlopen(u, timeout=20) as r:
        return json.loads(r.read())


def seeds_from(randomness: str, n: int, lo: int, tag: str) -> list[int]:
    b = bytes.fromhex(randomness)
    out, i = [], 0
    while len(out) < n:
        s = int.from_bytes(hashlib.sha256(tag.encode() + b + i.to_bytes(4, "big")).digest()[:4],
                           "big") % 90000 + lo
        if s not in out:
            out.append(s)
        i += 1
    return out


def timestamp(path: pathlib.Path) -> str:
    q, t = path.with_suffix(".tsq"), path.with_suffix(".tsr")
    subprocess.run(["openssl", "ts", "-query", "-data", str(path), "-sha256", "-cert",
                    "-out", str(q)], check=True)
    for tsa in ("https://timestamp.sectigo.com", "https://timestamp.digicert.com"):
        subprocess.run(["curl", "-sS", "--max-time", "40", "-H",
                        "Content-Type: application/timestamp-query", "--data-binary",
                        f"@{q}", tsa, "-o", str(t)], check=False)
        v = subprocess.run(["openssl", "ts", "-verify", "-data", str(path), "-in", str(t),
                            "-CAfile", "/etc/ssl/certs/ca-certificates.crt"],
                           capture_output=True, text=True)
        if "Verification: OK" in v.stdout + v.stderr:
            return tsa
    return "FAILED"


def main() -> None:
    d1 = drand()
    time.sleep(31)
    d2 = drand()
    assert d2["round"] > d1["round"]

    arms = {
        "HUMAN": {"proc": dict(screening_mode="fail_fast_1ex", dedup_semantics=True,
                               diag_prior_strength=0.65, memory_boost=0.25,
                               use_lifted_schemas=False, compose_budget_frac=0.35,
                               adv_screen_first=True), "mult": 6, "registry": False},
        "AI_SG": {"proc": dict(screening_mode="fail_fast_1ex", dedup_semantics=True,
                               diag_prior_strength=0.65, memory_boost=0.25,
                               use_lifted_schemas=False, compose_budget_frac=0.35,
                               adv_screen_first=True, stream_mode="budget_filled",
                               two_cap=2000, virtual_stage1=True, virt_k=8),
                  "mult": 6, "registry": False},
        "V2_FULL": {"proc": dict(screening_mode="fail_fast_1ex", dedup_semantics=True,
                                 diag_prior_strength=0.65, memory_boost=0.25,
                                 use_lifted_schemas=False, compose_budget_frac=0.35,
                                 adv_screen_first=True, stream_mode="budget_filled",
                                 two_cap=2000, virtual_stage1=True, virt_k=8,
                                 v2_mode=True, v2_phase_a=0.55, v2_phase_b=0.25,
                                 v2_phase_c=0.20, v2_failure_guided=True, v2_invent=True),
                    "mult": 6, "registry": True},
        "V2_NO_INVENT": {"proc": dict(screening_mode="fail_fast_1ex", dedup_semantics=True,
                                      diag_prior_strength=0.65, memory_boost=0.25,
                                      use_lifted_schemas=False, compose_budget_frac=0.35,
                                      adv_screen_first=True, stream_mode="budget_filled",
                                      two_cap=2000, virtual_stage1=True, virt_k=8,
                                      v2_mode=True, v2_phase_a=0.55, v2_phase_b=0.25,
                                      v2_phase_c=0.20, v2_failure_guided=True, v2_invent=False),
                         "mult": 6, "registry": False},
        "V2_NO_ADAPT": {"proc": dict(screening_mode="fail_fast_1ex", dedup_semantics=True,
                                     diag_prior_strength=0.65, memory_boost=0.25,
                                     use_lifted_schemas=False, compose_budget_frac=0.35,
                                     adv_screen_first=True, stream_mode="budget_filled",
                                     two_cap=2000, virtual_stage1=True, virt_k=8,
                                     v2_mode=True, v2_phase_a=0.75, v2_phase_c=0.25,
                                     v2_failure_guided=False, v2_invent=True),
                        "mult": 6, "registry": True},
        "V2_NO_REGISTRY": {"proc": dict(screening_mode="fail_fast_1ex", dedup_semantics=True,
                                        diag_prior_strength=0.65, memory_boost=0.25,
                                        use_lifted_schemas=False, compose_budget_frac=0.35,
                                        adv_screen_first=True, stream_mode="budget_filled",
                                        two_cap=2000, virtual_stage1=True, virt_k=8,
                                        v2_mode=True, v2_phase_a=0.55, v2_phase_b=0.25,
                                        v2_phase_c=0.20, v2_failure_guided=True, v2_invent=True),
                           "mult": 6, "registry": False},
        "RANDOM": {"proc": dict(screening_mode="fail_fast_1ex", dedup_semantics=True,
                                diag_prior_strength=0.65, memory_boost=0.25,
                                use_lifted_schemas=False, compose_budget_frac=0.35,
                                adv_screen_first=True, stream_mode="budget_filled",
                                two_cap=2000, virtual_stage1=True, virt_k=8,
                                v2_mode=True, v2_phase_a=0.80, v2_phase_c=0.20,
                                v2_failure_guided=False, v2_invent=False, v2_random=True),
                   "mult": 6, "registry": False},
    }

    pre = {
        "schema": "cain42.rsi.preregistration.v2",
        "status_line": STATUS,
        "study": "CAIN-42 RSI mission: adaptive discovery stream V2, autonomous primitive invention, and second-order improvement",
        "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "designer_disclosure": (
            "All procedures and the two new program skeletons (DUAL_SCAN, GENERIC_PIPE) were designed by Claude, an AI model, "
            "from diagnostics on development seeds only (500000-590000 namespace). The confirmatory seeds below did not exist "
            "before this freeze. No CAIN component rewrote its own source code. Any 'second-order' claim is restricted to "
            "measured improvement of the discovery procedure across generations, not to self-modification."),
        "development_disclosure": {
            "dev_seeds_namespace": "cain42-rsi-dev (500000-590000)",
            "v2_dev_n": 12,
            "v2_dev_result": {
                "HUMAN": 0.8250, "AI_SG": 0.8972, "V2_FULL": 0.9639,
                "V2_NO_INVENT": 0.8611, "V2_NO_REGISTRY": 0.9306,
                "V2_NO_ADAPT": 0.9667, "RANDOM": 0.8889,
                "V2_minus_AI_SG": 0.0667, "V2_minus_HUMAN": 0.1389,
                "V2_minus_NO_INVENT": 0.1028, "V2_minus_NO_REGISTRY": 0.0333,
                "false_positives": 0,
            },
            "frontier_disclosure": (
                "Exhaustive over the enumerated sub-grammar: 39/40 benchmark tasks are representable with an "
                "expanded two-stage space where stage 1 may be any single-stage program. Only alg_poly_drawdown "
                "lies outside; DUAL_SCAN + GENERIC_PIPE make it representable. This is a grammar-relative result."),
            "inventor_disclosure": (
                "The inventor enumerates within two new skeletons and a generic pipeline combinator; it is not an "
                "open-ended program synthesizer and does not read ground-truth task functions."),
            "selection": "V2_FULL is the preregistered treatment; V2_NO_ADAPT and V2_NO_REGISTRY are ablations, not candidate winners.",
        },
        "arms": arms,
        "primary": {
            "id": "P1",
            "treatment": "V2_FULL", "control": "AI_SG",
            "metric": "final_all_solve_rate",
            "sesoi": 0.03,
            "hypothesis": "At equal nominal evaluation budget, V2 solves more held-out tasks than the HDA-1 AI_SG stream.",
        },
        "secondary": [
            {"id": "P2", "treatment": "V2_FULL", "control": "HUMAN", "metric": "final_all_solve_rate", "sesoi": 0.05},
            {"id": "S1", "treatment": "V2_FULL", "control": "V2_NO_INVENT", "metric": "final_all_solve_rate", "sesoi": 0.03},
            {"id": "S2", "treatment": "V2_FULL", "control": "V2_NO_REGISTRY", "metric": "final_all_solve_rate", "sesoi": 0.02},
            {"id": "S3", "treatment": "V2_FULL", "control": "V2_NO_ADAPT", "metric": "final_all_solve_rate", "sesoi": 0.0},
            {"id": "S4", "treatment": "V2_FULL", "control": "HUMAN", "metric": "transfer_dynamic_rate", "sesoi": 0.05},
            {"id": "S5", "treatment": "AI_SG", "control": "HUMAN", "metric": "final_all_solve_rate", "sesoi": 0.05},
        ],
        "decision_rule": {
            "rule": ("P1 and P2 must each pass on BOTH independent seed sets: mean paired difference >= SESOI, "
                     "two-sided 95% t interval lower bound > 0, full-ledger compute ratio V2_FULL/AI_SG <= 1.5 "
                     "(V2_FULL/HUMAN <= 3.0), and zero V2_FULL false positives. Otherwise the honest verdict is FAIL."),
            "pass_verdict": "V2_BEATS_AI_SG_AND_HUMAN_DESIGN",
            "fail_verdict": "V2_DOES_NOT_BEAT_BASELINES",
            "compute_note": "Equal nominal budget (BASE_EVAL_BUDGET*6 per attempt for every arm). Full ledger counts every evaluation, including fresh-task, final-evaluation and transfer search.",
        },
        "rsi": {
            "primary": {
                "id": "R1", "treatment": "RECURSIVE", "control": "FROZEN",
                "metric": "final_process_solve", "sesoi": 0.05,
                "hypothesis": "Recursive meta-improvement of the discovery profile produces a more capable primitive-discovery process on fresh tasks with an empty library.",
            },
            "secondary": [
                {"id": "R2", "treatment": "RECURSIVE", "control": "SINGLE", "metric": "final_process_solve", "sesoi": 0.03},
                {"id": "R3", "treatment": "RECURSIVE", "control": "RANDOM", "metric": "final_process_solve", "sesoi": 0.03},
            ],
            "decision_rule": ("R1 and R2 must pass on BOTH seed sets (mean paired difference >= SESOI, CI low > 0, zero false positives). "
                              "If they do not, no second-order RSI claim is made, even if object-level performance improves."),
            "gens": 8, "meta_generations": [2, 4, 6],
            "pass_verdict": "SECOND_ORDER_RSI_SUPPORTED",
            "fail_verdict": "SECOND_ORDER_RSI_NOT_SUPPORTED",
        },
        "salts": {
            "A": {"drand_round": d1["round"], "randomness": d1["randomness"],
                  "v2_seeds": seeds_from(d1["randomness"], 30, 600000, "v2"),
                  "rsi_seeds": seeds_from(d1["randomness"], 20, 650000, "rsi")},
            "B": {"drand_round": d2["round"], "randomness": d2["randomness"],
                  "v2_seeds": seeds_from(d2["randomness"], 30, 700000, "v2"),
                  "rsi_seeds": seeds_from(d2["randomness"], 20, 750000, "rsi")},
        },
        "seed_derivation": "SHA256(tag || drand_randomness || uint32_be(i))[:4] mod 90000 + offset (V2 A:600000 B:700000; RSI A:650000 B:750000)",
        "stopping_rule": "every (arm, seed) runs exactly once; no optional stopping; no exclusions",
        "exclusion_rule": "none",
        "hashed_files": {f: sha(REPO / f) for f in HASHED},
    }
    OUT.mkdir(exist_ok=True)
    PRE.write_text(json.dumps(pre, indent=1) + "\n")
    tsa = timestamp(PRE)
    (OUT / "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.tsa.txt").write_text(tsa + "\n")
    md = [
        "# CAIN_SECOND_ORDER_RSI_PREREGISTRATION",
        "", f"Status: {STATUS}", "",
        f"Frozen at: {pre['frozen_at']}  ",
        f"Drand rounds: A={d1['round']}  B={d2['round']}  ",
        f"Timestamp authority: {tsa}  ",
        f"Preregistration SHA-256: `{sha(PRE)}`", "",
        "## Primary (V2)", "",
        f"- P1: V2_FULL vs AI_SG on `final_all_solve_rate`, SESOI +{pre['primary']['sesoi']}, 30 seeds/salt, both salts.",
        "- P2: V2_FULL vs HUMAN, SESOI +0.05, both salts.",
        "- Compute gate: full-ledger V2/AI_SG ratio <= 1.5; V2/HUMAN <= 3.0; zero false positives.", "",
        "## Primary (second-order RSI)", "",
        "- R1: RECURSIVE vs FROZEN on `final_process_solve` (empty-library, fresh probe tasks), SESOI +0.05.",
        "- R2: RECURSIVE vs SINGLE, SESOI +0.03. Both salts required.",
        "- If R1/R2 fail, no second-order RSI claim is made regardless of object-level gains.", "",
        "## Development disclosure",
        "",
        "All development used seeds in the `cain42-rsi-dev` namespace (500000-590000). The confirmatory seeds above were drawn from drand after development ended.",
        "", "## Integrity",
        "",
        "Every hashed file is required to match at run time; the runner refuses otherwise. This file is RFC-3161 timestamped.",
    ]
    (OUT / "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.md").write_text("\n".join(md) + "\n")
    print("frozen", sha(PRE), "tsa", tsa, "rounds", d1["round"], d2["round"])


if __name__ == "__main__":
    main()
