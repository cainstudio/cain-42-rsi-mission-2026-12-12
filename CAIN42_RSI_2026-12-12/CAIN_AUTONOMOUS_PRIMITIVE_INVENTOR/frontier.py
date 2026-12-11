"""Capability-frontier oracle for CAIN-42.

For each benchmark task this module answers a precise, non-stochastic question:
does the *enumerated* program space contain a candidate that matches the
observable train+val+adversarial examples and the untouched held-out test set?

  R  reachable in the enumerated space (a matching program exists)
  F  search-failure class: a matching program exists, so failure is search, not
     representation (only meaningful when the stochastic search also failed)
  M  missing-primitive class: no program in the current space matches train+val,
     but a program in the extended space does
  D  outside both enumerated spaces (relative to this grammar)

The oracle is exhaustive over the space it enumerates, but the space is a finite
sub-grammar; "outside" never means "mathematically unsolvable".
"""
from __future__ import annotations

import itertools
import random
from typing import Any, Iterable

from cain.ksr81r import domains as D
from cain.ksr81r import micro_ir as IR
from cain.rsi42 import ext_ir as X


def task_instance(task_id: str, seed: int, tag: str) -> dict:
    return D.build_task_instance(task_id, seed, tag)


def _match(prog: dict, examples: Iterable[tuple[Any, Any]]) -> tuple[bool, int]:
    ops = 0
    for x, y in examples:
        ops += 1
        try:
            if IR.run_micro_program(prog, x) != y:
                return False, ops
        except Exception:
            return False, ops
    return True, ops


def candidate_matches_task(prog: dict, task: dict) -> dict:
    """Full gate: train -> val+adv -> test (same order as the frozen engine)."""
    ok, o1 = _match(prog, task["train"])
    if not ok:
        return {"match": False, "stage": "train", "ops": o1}
    ok, o2 = _match(prog, task["adv"][:2] + task["val"] + task["adv"][2:])
    if not ok:
        return {"match": False, "stage": "val_adv", "ops": o1 + o2}
    ok, o3 = _match(prog, task["test"])
    return {"match": bool(ok), "stage": "test" if ok else "test_fail",
            "ops": o1 + o2 + o3}


def _single_space(domain: str, out_type: str, extended: bool) -> list[dict]:
    progs = IR.enumerate_single_stage_space(domain, out_type)
    if extended:
        progs = progs + X.enumerate_dual_space(domain, out_type) + X.enumerate_dist_space(out_type)
    return progs


def _two_stage_space(domain: str, out_type: str, stage1_pool: list[dict],
                     base_combos: bool = True) -> list[dict]:
    """Expanded two-stage space: FIRST stage may be any valid single-stage list
    program, not only an already-invented library primitive."""
    progs: list[dict] = []
    if domain == "graph":
        if out_type == "int":
            for p1 in stage1_pool:
                for comb in ("emit_mask_sum_vals", "emit_weighted_vals", "emit_ge3_max_vals"):
                    progs.append({"kind": "TWO_STAGE_COMP", "stage1": p1, "combiner": comb})
        else:
            for i, p1 in enumerate(stage1_pool):
                for j, p2 in enumerate(stage1_pool):
                    if i != j:
                        progs.append({"kind": "TWO_STAGE_COMP", "stage1": p1,
                                      "stage1b": p2, "combiner": "emit_diff_two_prims"})
        return progs

    if out_type == "list":
        for p1 in stage1_pool:
            progs.append({"kind": "TWO_STAGE_COMP", "stage1": p1, "combiner": "emit_abs_x_minus_z"})
        for i, p1 in enumerate(stage1_pool):
            for j, p2 in enumerate(stage1_pool):
                if i != j:
                    progs.append({"kind": "TWO_STAGE_COMP", "stage1": p1,
                                  "stage1b": p2, "combiner": "emit_diff_two_prims"})
        pipe_combs = ("pipe_direct", "pipe_x_minus_z", "pipe_z_minus_x")
        s2_emits = ("vec",)
    else:
        for p1 in stage1_pool:
            progs.append({"kind": "TWO_STAGE_COMP", "stage1": p1, "combiner": "emit_max_z_minus_x"})
        pipe_combs = ("pipe_direct", "pipe_x_minus_z", "pipe_above_half_z")
        s2_emits = ("last", "max_vec", "sum_vec")

    for p1 in stage1_pool:
        for comb in pipe_combs:
            for ftag, otag, ast in IR.SEQ_STEP_TEMPLATES:
                for em in s2_emits:
                    progs.append({"kind": "TWO_STAGE_COMP", "stage1": p1, "combiner": comb,
                                  "stage2": {"kind": "SEQ_SCAN", "init": "const_0",
                                             "step_ast": ast, "emit": em,
                                             "family_tag": ftag, "step_tag": otag}})
                    if otag in ("max", "min", "ewma_100"):
                        progs.append({"kind": "TWO_STAGE_COMP", "stage1": p1, "combiner": comb,
                                      "stage2": {"kind": "SEQ_SCAN", "init": "first_x",
                                                 "step_ast": ast, "emit": em,
                                                 "family_tag": ftag, "step_tag": otag}})
    return progs


def _oracle(space: list[dict], task: dict, max_ops: int = 50_000_000) -> dict:
    ops = 0
    near_miss = 0
    for p in space:
        r = candidate_matches_task(p, task)
        ops += r["ops"]
        if r["stage"] == "test_fail":
            near_miss += 1
        if r["match"]:
            return {"found": True, "program": p, "ops": ops, "near_misses": near_miss}
        if ops > max_ops:
            return {"found": False, "truncated": True, "ops": ops, "near_misses": near_miss}
    return {"found": False, "truncated": False, "ops": ops, "near_misses": near_miss}


def analyse_task(task_id: str, seed: int = 424242, extended: bool = True) -> dict:
    task = task_instance(task_id, seed, "frontier")
    dom, out = task["domain"], task["out_type"]
    single = _single_space(dom, out, extended)
    stage1 = _single_space(dom, "list", extended)
    two = _two_stage_space(dom, out, stage1)

    r_single = _oracle(single, task)
    r_two = _oracle(two, task) if not r_single["found"] else {"found": False, "skipped": True, "ops": 0}
    found = r_single["found"] or r_two["found"]
    prog = r_single.get("program") or r_two.get("program")
    return {
        "task_id": task_id, "domain": dom, "out_type": out, "tier": task["tier"],
        "enumerated_space": "extended" if extended else "frozen",
        "reachable": bool(found),
        "found_in": "single" if r_single["found"] else ("two_stage" if r_two["found"] else None),
        "program": prog,
        "program_kind": prog["kind"] if prog else None,
        "oracle_ops": r_single["ops"] + r_two.get("ops", 0),
        "near_misses": r_single.get("near_misses", 0) + r_two.get("near_misses", 0),
        "space_sizes": {"single": len(single), "two_stage": len(two)},
    }


ALL_TASK_IDS = [t["id"] for t in D.TASK_SPECS]
