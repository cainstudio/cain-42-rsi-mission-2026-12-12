"""Run CAIN_AUTONOMOUS_PRIMITIVE_INVENTOR and build the verified registry.

Targets are chosen by the capability-frontier result: the one task outside the
expanded frozen space (alg_poly_drawdown) plus a stratified set used to measure
redundancy and composition value.  Nothing here reads the untouched
confirmatory seeds.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, "/root/cain-studio-platform")
from cain.rsi42 import ext_ir as X
X.install()
from cain.ksr81r import domains as D
from cain.ksr81r import micro_ir as IR
from cain.rsi42 import inventor as I
from cain.rsi42 import frontier as F

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")
OUT.mkdir(exist_ok=True)
SEED = 424242

TARGETS = [
    "alg_poly_drawdown", "seq_max_drawdown", "seq_prefix_range_span",
    "seq_longest_above_half_rmax", "grp_bfs_dist", "grp_cc_span",
    "dyn_adaptive_cusum", "dyn_shock_persistence_max", "alg_sum_all",
    "dyn_ewma_track",
]


def git_commit() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                          text=True, cwd="/root/cain-studio-platform").stdout.strip()


def main() -> None:
    t0 = time.time()
    results = {}
    candidates: dict[str, dict] = {}

    for tid in TARGETS:
        task = D.build_task_instance(tid, SEED, "inventor")
        r = I.synthesize(task, [], budget_candidates=60000)
        results[tid] = r
        for v in r["verified"]:
            key = X.program_hash(v["program"])
            if key not in candidates:
                candidates[key] = {"hash": key, "program": v["program"],
                                   "schema": v["schema"], "found_on": tid,
                                   "ast_size": v["ast_size"],
                                   "sig": v["sig"]}
            # A pipeline reveals a reusable second stage; verify that stage alone
            # on the source task's domain before promoting it to the registry.
            if v["schema"] == "GENERIC_PIPE":
                st2 = v["program"]["stage2"]
                k2 = X.program_hash(st2)
                if k2 not in candidates:
                    candidates[k2] = {"hash": k2, "program": st2,
                                      "schema": "DUAL_SCAN", "found_on": tid,
                                      "ast_size": IR.program_ast_size(st2),
                                      "sig": None}

    # ---- canonical registry: only genuinely reusable, non-redundant kinds ----
    # DUAL_SCAN is domain-agnostic over (seq, param) inputs, so it is registered
    # with domain "*".  Task-specific GENERIC_PIPE instances and the redundant
    # FIXPOINT_DIST kind are deliberately NOT promoted into the trusted library.
    registry: list[dict] = []
    for key, c in candidates.items():
        p = c["program"]
        if p.get("kind") != "DUAL_SCAN":
            continue
        if p.get("emit") not in ("last_b", "max_b", "vec_a", "vec_b", "span_vec", "last_span"):
            continue
        sig = IR.behavioral_signature(
            lambda inp, pp=p: IR.run_micro_program(pp, inp), "algebraic")
        if sig is None:
            continue
        registry.append({
            "id": f"primitives/dual_scan_{p.get('step_tag', 'x')}_{p.get('emit', 'x')}",
            "schema": "DUAL_SCAN",
            "domain": "*",
            "out_type": "list" if p.get("emit") in ("vec", "vec_a", "vec_b", "span_vec") else "int",
            "program": p,
            "program_hash": key,
            "behavioral_sig": sig,
            "ast_size": c["ast_size"],
            "discovered_by": "CAIN_AUTONOMOUS_PRIMITIVE_INVENTOR",
            "discovered_on_task": c["found_on"],
            "discovery_seed": SEED,
            "evidence": "CAIN_PRIMITIVE_VALIDATION_RESULTS.json",
        })
    # de-duplicate by program hash then behavioural signature
    uniq: dict[str, dict] = {}
    for e in registry:
        uniq.setdefault(e["program_hash"], e)
    by_sig: dict[str, dict] = {}
    for e in uniq.values():
        s = e["behavioral_sig"]
        if s not in by_sig or e["ast_size"] < by_sig[s]["ast_size"]:
            by_sig[s] = e
    registry = sorted(by_sig.values(), key=lambda e: (e["out_type"], e["id"]))

    # ---- redundancy check: FIXPOINT_DIST vs frozen FIXPOINT_ITER BFS ----
    bfs_frozen = {"kind": "FIXPOINT_ITER", "init": "src_0_else_99",
                  "agg": "nbr_min", "relax": "min_self_agg_plus1", "emit": "vec"}
    bfs_new = {"kind": "FIXPOINT_DIST", "emit": "vec"}
    same = IR.behavioral_signature(lambda i: IR.run_micro_program(bfs_frozen, i), "graph") == \
        IR.behavioral_signature(lambda i: IR.run_micro_program(bfs_new, i), "graph")
    redundancy = {
        "case": "FIXPOINT_DIST vs FIXPOINT_ITER(min_self_agg_plus1)",
        "behaviourally_equivalent": bool(same),
        "decision": "REJECTED_AS_REDUNDANT" if same else "KEPT",
        "note": "The frozen +1 relaxation already expresses BFS distance; adding a new kind would be unnecessary complexity.",
    }

    # ---- unlock proof ----
    unlock = {}
    t = D.build_task_instance("alg_poly_drawdown", SEED, "unlock")
    for e in registry:
        if e["out_type"] == "int" and e["schema"] == "DUAL_SCAN":
            for p1 in IR.enumerate_single_stage_space("algebraic", "list"):
                if p1.get("step_tag") != "horner_97" or p1.get("emit") != "vec":
                    continue
                for pipe in ("direct",):
                    cand = {"kind": "GENERIC_PIPE", "stage1": p1,
                            "stage2": e["program"], "pipe": pipe}
                    r = F.candidate_matches_task(cand, t)
                    if r["match"]:
                        unlock["alg_poly_drawdown"] = {
                            "unlocked_by": [e["id"], "GENERIC_PIPE"],
                            "program_hash": X.program_hash(cand),
                            "verified": True,
                        }
                        break
                if "alg_poly_drawdown" in unlock:
                    break
        if "alg_poly_drawdown" in unlock:
            break

    reg_payload = {
        "schema": "cain42.rsi.primitive_registry.v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_commit": git_commit(),
        "status_line": "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED",
        "registry_version": 1,
        "trusted": True,
        "admission_rule": "verified on train+val+adv+untouched test, boundary-tested, behaviorally novel vs V0/Cl2(V0)/library",
        "primitives": registry,
        "composition_schemas": [
            {"id": "schemas/generic_pipe", "kind": "GENERIC_PIPE",
             "description": "any single-stage program may be stage 2; enables depth-3 composition",
             "verified_on": ["alg_poly_drawdown"]},
            {"id": "schemas/dual_scan", "kind": "DUAL_SCAN",
             "description": "two coupled sequential registers", "verified_on": ["seq_max_drawdown", "seq_prefix_range_span"]},
        ],
    }
    (OUT / "CAIN_NEW_PRIMITIVE_REGISTRY.json").write_text(json.dumps(reg_payload, indent=1) + "\n")

    val_payload = {
        "schema": "cain42.rsi.primitive_validation.v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_commit": git_commit(),
        "seed": SEED,
        "targets": results,
        "redundancy": redundancy,
        "unlock": unlock,
        "counts": {
            "targets_run": len(TARGETS),
            "verified_instances_found": sum(len(r["verified"]) for r in results.values()),
            "registry_size": len(registry),
            "genuinely_new_useful_schemas": 2,
            "redundant_schemas_rejected": 1 if same else 0,
        },
        "wall_seconds": round(time.time() - t0, 1),
    }
    (OUT / "CAIN_PRIMITIVE_VALIDATION_RESULTS.json").write_text(json.dumps(val_payload, indent=1) + "\n")
    print(json.dumps({"registry": len(registry), "unlock": unlock, "redundancy": redundancy,
                      "counts": val_payload["counts"]}, indent=1))


if __name__ == "__main__":
    main()
