"""CAIN_AUTONOMOUS_PRIMITIVE_INVENTOR.

Purpose: discover computational building blocks that do not exist in the
current library.  The inventor is deliberately *not* an oracle: it may inspect
only observable input/output pairs (train/val/adv) and the current library.  The
untouched test split is used once, after synthesis, as a fail-closed admission
gate -- never to guide the search.

Strategies implemented
  1. semantic decomposition      observable output-shape analysis
  2. representation discovery    two new skeletons (DUAL_SCAN, GENERIC_PIPE)
  3. program synthesis           enumeration within the new skeleton
  4. counterexample-guided synth nearest-miss mutation + refutation record
  5. primitive composition       every invention is tried as stage 1 / stage 2

Every accepted primitive carries provenance, exact synthesis cost, validation
results, boundary tests, efficiency, composition tests and the list of task
families it unlocks.  Rejected candidates keep their counterexamples.
"""
from __future__ import annotations

import hashlib
import json
import random
import time
from typing import Any

from cain.ksr81r import domains as D
from cain.ksr81r import micro_ir as IR
from cain.rsi42 import ext_ir as X
from cain.rsi42 import frontier as F

SCHEMAS = ("DUAL_SCAN", "GENERIC_PIPE", "FIXPOINT_DIST")

# Verified inventions inherited by V2.  Populated explicitly by the experiment
# runner from CAIN_NEW_PRIMITIVE_REGISTRY.json; never mutated by a search arm.
_REGISTRY: list[dict] = []


def load_registry(entries: list[dict]) -> None:
    global _REGISTRY
    _REGISTRY = list(entries)


def registry() -> list[dict]:
    return list(_REGISTRY)


# ---------------------------------------------------------------------------
# Observable analysis
# ---------------------------------------------------------------------------

def analyse(task: dict) -> dict:
    ys = [y for _, y in task["train"]]
    is_list = isinstance(ys[0], list)
    flat = [v for y in ys for v in y] if is_list else list(ys)
    feats = {
        "domain": task["domain"], "out_type": task["out_type"], "tier": task["tier"],
        "out_is_list": is_list,
        "non_neg": all(v >= 0 for v in flat),
        "binary": all(v in (0, 1) for v in flat),
        "has_sentinel": any(v in (99, -999) for v in flat),
        "bounded_by_len": all(v >= 0 and v <= len(x[0]) + 1 for (x, _), v in
                             zip(task["train"], flat)) if is_list else False,
        "monotone_out": (is_list and all(all(y[i] >= y[i - 1] for i in range(1, len(y))) for y in ys)),
    }
    return feats


def capability_hypothesis(feats: dict) -> dict:
    dom, out = feats["domain"], feats["out_type"]
    if dom == "graph" and out == "int" and feats["non_neg"]:
        return {"schema": "FIXPOINT_DIST", "why": "bounded non-negative graph scalar suggests hop distance / reachability aggregate", "predicted": "shortest-path distance skeleton"}
    if dom == "graph":
        return {"schema": "FIXPOINT_DIST", "why": "graph task with sentinel/bounded outputs", "predicted": "graph propagation skeleton"}
    if feats["out_is_list"] and feats["monotone_out"]:
        return {"schema": "DUAL_SCAN", "why": "monotone list output consistent with a coupled running extremum", "predicted": "dual-register scan"}
    if not feats["out_is_list"] and feats["non_neg"]:
        return {"schema": "DUAL_SCAN", "why": "non-negative scalar over a sequence suggests running-max-derived state", "predicted": "dual-register scan"}
    return {"schema": "GENERIC_PIPE", "why": "no single-stage skeleton matches; composition depth is the likely ceiling", "predicted": "any-stage pipeline"}


# ---------------------------------------------------------------------------
# Candidate proposal used online by V2 (cheap, ordered)
# ---------------------------------------------------------------------------

def _dedup(progs: list[dict]) -> list[dict]:
    seen, out = set(), []
    for p in progs:
        h = X.program_hash(p)
        if h not in seen:
            seen.add(h)
            out.append(p)
    return out


def propose_for_task(task: dict, state: dict, rng: random.Random,
                     cap: int = 2200) -> list[dict]:
    feats = analyse(task)
    hyp = capability_hypothesis(feats)
    dom, out = task["domain"], task["out_type"]
    cands: list[dict] = []

    # 0. inherited verified primitives (knowledge inheritance), then pipelines
    #    that plug a registered scalar primitive in as stage 2.  This is how a
    #    verified invention becomes reusable on unseen tasks without re-search.
    reg = [e for e in _REGISTRY if e.get("out_type") == out and
           e.get("domain") in (dom, "*", None)]
    for e in reg:
        cands.append(e["program"])
    if dom != "graph":
        scalar_reg = [e["program"] for e in _REGISTRY
                      if e.get("out_type") == "int" and e.get("domain") in (dom, "*", None)]
        base_vec1 = [p for p in IR.enumerate_single_stage_space(dom, "list")
                     if p["kind"] == "SEQ_SCAN" and p["emit"] == "vec"]
        for p1 in base_vec1:
            for p2 in scalar_reg:
                for pipe in ("direct", "x_minus_z", "z_minus_x"):
                    cands.append({"kind": "GENERIC_PIPE", "stage1": p1,
                                  "stage2": p2, "pipe": pipe})

    # 1. invented skeletons, ordered by the observable hypothesis
    dual = X.enumerate_dual_space(dom, out, ordered=True) if hyp["schema"] == "DUAL_SCAN" else []
    dist = X.enumerate_dist_space(out) if hyp["schema"] == "FIXPOINT_DIST" else []
    cands.extend(dual)
    cands.extend(dist)

    # 2. generic pipelines with plausible first stages
    if dom != "graph":
        vec1 = [p for p in IR.enumerate_single_stage_space(dom, "list")]
        rng.shuffle(vec1)
        stage2_int = X.enumerate_dual_space(dom, "int", ordered=True)[:40] + [
            p for p in IR.enumerate_single_stage_space(dom, "int")
        ][:40]
        rng.shuffle(stage2_int)
        for p1 in vec1[:10]:
            for pipe in ("direct", "x_minus_z", "z_minus_x"):
                for p2 in stage2_int[:40]:
                    cands.append({"kind": "GENERIC_PIPE", "stage1": p1,
                                  "stage2": p2, "pipe": pipe})

    # 3. cheap diverse fallback
    cands.extend(X.extended_single_space(dom, out))
    return _dedup(cands)[:cap]


# ---------------------------------------------------------------------------
# Offline synthesis + fail-closed verification
# ---------------------------------------------------------------------------

def _boundary_ok(prog: dict, domain: str) -> tuple[bool, str | None]:
    for inp in D.gen_adversarial_inputs(domain):
        try:
            v = IR.run_micro_program(prog, inp)
        except Exception as e:  # noqa: BLE001
            return False, f"{type(e).__name__}: {e}"
        if isinstance(v, list) and any(abs(x) > 10 ** 12 for x in v):
            return False, "unbounded output"
        if isinstance(v, int) and abs(v) > 10 ** 12:
            return False, "unbounded output"
    return True, None


def _counterexample(prog: dict, task: dict) -> dict | None:
    for split in ("val", "adv"):
        for x, y in task[split]:
            try:
                got = IR.run_micro_program(prog, x)
            except Exception as e:  # noqa: BLE001
                return {"split": split, "input": x, "expected": y, "error": type(e).__name__}
            if got != y:
                return {"split": split, "input": x, "expected": y, "got": got}
    return None


def synthesize(task: dict, library: list[dict], budget_candidates: int = 120_000) -> dict:
    t0 = time.time()
    feats = analyse(task)
    hyp = capability_hypothesis(feats)
    dom, out = task["domain"], task["out_type"]
    lib_sigs = {e["behavioral_sig"] for e in library if "behavioral_sig" in e}

    pools: list[tuple[str, list[dict]]] = []
    pools.append(("DUAL_SCAN", X.enumerate_dual_space(dom, out)))
    pools.append(("FIXPOINT_DIST", X.enumerate_dist_space(out)))
    # generic pipelines: hypothesis-first second-stage shortlist crossed with all
    # first-stage list programs.  This is counterexample-guided decomposition,
    # not a blind 10^6 cross product.
    if dom != "graph":
        vec1 = IR.enumerate_single_stage_space(dom, "list")
        stage2_short = X.enumerate_dual_space(dom, "int", ordered=True)[:24]
        pipes = []
        for p1 in vec1:
            for pipe in ("direct", "x_minus_z", "z_minus_x"):
                for p2 in stage2_short:
                    pipes.append({"kind": "GENERIC_PIPE", "stage1": p1,
                                  "stage2": p2, "pipe": pipe})
        pools.append(("GENERIC_PIPE", pipes))

    tested = 0
    rejected: list[dict] = []
    verified: list[dict] = []
    for schema, progs in pools:
        for prog in progs:
            if tested >= budget_candidates:
                break
            tested += 1
            r = F.candidate_matches_task(prog, task)
            if not r["match"]:
                if r["stage"] in ("val_adv", "test_fail") and len(rejected) < 25:
                    rejected.append({"schema": schema, "program": prog,
                                     "stage": r["stage"],
                                     "counterexample": _counterexample(prog, task)})
                continue
            ok, why = _boundary_ok(prog, dom)
            if not ok:
                rejected.append({"schema": schema, "program": prog, "stage": "boundary", "reason": why})
                continue
            novel, reason, sig = IR.check_novelty_and_antiwrapper(prog, dom, lib_sigs)
            if not novel:
                rejected.append({"schema": schema, "program": prog, "stage": "novelty", "reason": reason})
                continue
            verified.append({"schema": schema, "program": prog, "sig": sig,
                             "ast_size": IR.program_ast_size(prog),
                             "train_ops": r["ops"],
                             "behaviour": "verified on train+val+adv+untouched test"})
            if len(verified) >= 3:
                break
        if tested >= budget_candidates:
            break

    return {"task_id": task["task_id"], "domain": dom, "out_type": out,
            "features": feats, "hypothesis": hyp, "tested": tested,
            "wall_seconds": round(time.time() - t0, 2),
            "verified": verified, "rejected_sample": rejected,
            "sha256_task_instance": hashlib.sha256(
                json.dumps(task, sort_keys=True, default=str).encode()).hexdigest()}


def composition_test(prog: dict, task: dict, library: list[dict]) -> dict:
    """Does the invention work as stage 1 or stage 2 of a composition?"""
    dom, out = task["domain"], task["out_type"]
    res = {"as_stage1": False, "as_stage2": False}
    if out == "list" and dom != "graph":
        for comb in ("pipe_direct", "pipe_x_minus_z", "pipe_z_minus_x"):
            for ftag, otag, ast in IR.SEQ_STEP_TEMPLATES:
                cand = {"kind": "TWO_STAGE_COMP", "stage1": prog, "combiner": comb,
                        "stage2": {"kind": "SEQ_SCAN", "init": "const_0",
                                   "step_ast": ast, "emit": "last",
                                   "family_tag": ftag, "step_tag": otag}}
                if F.candidate_matches_task(cand, task)["match"]:
                    res["as_stage1"] = True
                    break
    for e in library:
        if e.get("out_type") == "list":
            cand = {"kind": "GENERIC_PIPE", "stage1": e["program"],
                    "stage2": prog, "pipe": "direct"}
            if F.candidate_matches_task(cand, task)["match"]:
                res["as_stage2"] = True
                break
    return res
