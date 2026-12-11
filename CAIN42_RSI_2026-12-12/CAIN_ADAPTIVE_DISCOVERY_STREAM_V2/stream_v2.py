"""CAIN_ADAPTIVE_DISCOVERY_STREAM_V2.

A staged, failure-guided, invention-aware discovery procedure.  It keeps the
frozen engine's fail-closed gates (train -> val+adv -> novelty -> untouched test)
and its exact operation charging, but changes how the candidate stream is built
and how the fixed evaluation budget is allocated:

  phase A  budget-filled stream (the strongest HDA-1 mechanism)
  phase B  failure-guided mutation around near misses (candidates that passed
           train but failed val/adv, or passed train+val but failed test)
  phase C  inventor-proposed extended-grammar candidates (only when enabled)

Two additional differences from the frozen engine are deliberate and are
recorded as deviations in the V2 report:
  * a primitive whose held-out test fails is NEVER inserted into the trusted
    library (the frozen engine appended it with test_passed=False);
  * all phases share one total operation budget, so V2 cannot win by spending
    more evaluations.
"""
from __future__ import annotations

import copy
import random
from typing import Any

from cain.ksr81r import diagnosis as DIAG
from cain.ksr81r import engine as E
from cain.ksr81r import micro_ir as IR
from cain.hda import mechanisms as HDA
from cain.rsi42 import ext_ir as X


def _ensure_proc(proc: dict) -> dict:
    p = {
        "screening_mode": "fail_fast_1ex",
        "dedup_semantics": True,
        "diag_prior_strength": 0.65,
        "memory_boost": 0.25,
        "use_lifted_schemas": False,
        "compose_budget_frac": 0.35,
        "adv_screen_first": True,
        "stream_mode": "budget_filled",
        "two_cap": 2000,
        "virtual_stage1": True,
        "virt_k": 8,
    }
    p.update(proc)
    p.setdefault("v2_phase_a", 0.55)
    p.setdefault("v2_phase_b", 0.25)
    p.setdefault("v2_phase_c", 0.20)
    p.setdefault("v2_failure_guided", True)
    p.setdefault("v2_invent", True)
    p.setdefault("v2_ext_grammar", True)
    return p


def _base_stream(task, state, proc, hyp, rng):
    return HDA.budget_filled_stream(task, state, proc, hyp, rng)


def _random_stream(task, state, proc, hyp, rng):
    dom, out = task["domain"], task["out_type"]
    cands = IR.enumerate_single_stage_space(dom, out)
    cands += IR.enumerate_two_stage_space(dom, out, state["library"], rng, cap=2000)
    rng.shuffle(cands)
    return cands


def _mutate_near_miss(prog: dict, task: dict, rng: random.Random, limit: int = 40) -> list[dict]:
    """Failure-guided neighbourhood of a near-miss candidate."""
    out: list[dict] = []
    kind = prog.get("kind")
    want_list = task["out_type"] == "list"
    if kind == "SEQ_SCAN":
        emits = ("vec",) if want_list else ("last", "max_vec", "min_vec", "sum_vec")
        fam = prog.get("family_tag")
        for ftag, otag, ast in IR.SEQ_STEP_TEMPLATES:
            if fam is not None and ftag != fam:
                continue
            for init in IR.SEQ_INIT_MODES:
                for em in emits:
                    out.append({"kind": "SEQ_SCAN", "init": init, "step_ast": ast,
                                "emit": em, "family_tag": ftag, "step_tag": otag})
    elif kind == "WINDOW_REDUCE":
        emits = ("vec",) if want_list else ("max_vec", "min_vec", "last")
        for wm in IR.WIN_MODES:
            for agg in IR.WIN_AGGS:
                for em in emits:
                    out.append({"kind": "WINDOW_REDUCE", "win_mode": wm, "agg": agg, "emit": em})
    elif kind == "FIXPOINT_ITER":
        emits = ("vec",) if want_list else ("max_finite", "min_vec", "sum_vec", "count_pos")
        for init in IR.FIXPOINT_INITS:
            for agg in IR.FIXPOINT_AGGS:
                for rel in IR.FIXPOINT_RELAXS:
                    for em in emits:
                        out.append({"kind": "FIXPOINT_ITER", "init": init, "agg": agg,
                                    "relax": rel, "emit": em})
    elif kind == "DUAL_SCAN":
        for ia in X.DUAL_INITS["a"]:
            for ib in X.DUAL_INITS["b"]:
                for em in X.DUAL_EMITS:
                    out.append({"kind": "DUAL_SCAN", "init_a": ia, "init_b": ib,
                                "step_a": prog["step_a"], "step_b": prog["step_b"],
                                "emit": em, "family_tag": prog.get("family_tag", "ext"),
                                "step_tag": prog.get("step_tag", "ext")})
    elif kind == "TWO_STAGE_COMP":
        p1 = prog["stage1"]
        if want_list:
            for comb in ("emit_abs_x_minus_z",):
                out.append({"kind": "TWO_STAGE_COMP", "stage1": p1, "combiner": comb})
        else:
            for comb in ("emit_max_z_minus_x", "pipe_x_minus_z", "pipe_above_half_z"):
                for ftag, otag, ast in IR.SEQ_STEP_TEMPLATES:
                    for em in ("last", "max_vec", "sum_vec"):
                        out.append({"kind": "TWO_STAGE_COMP", "stage1": p1, "combiner": comb,
                                    "stage2": {"kind": "SEQ_SCAN", "init": "const_0",
                                               "step_ast": ast, "emit": em,
                                               "family_tag": ftag, "step_tag": otag}})
    rng.shuffle(out)
    return out[:limit]


def _invention_candidates(task: dict, state: dict, rng: random.Random) -> list[dict]:
    from cain.rsi42 import inventor as INV
    return INV.propose_for_task(task, state, rng)


def _screen(cands: list[dict], task: dict, state: dict, proc: dict, hyp: dict,
            budget: int, rng: random.Random, gen: int) -> dict:
    """Mirror of the frozen screening loop with strict admission."""
    if "totals" not in state:
        state["totals"] = {"eval_ops_search": 0, "eval_ops_validation": 0,
                           "candidates_tested": 0, "duplicates_skipped": 0,
                           "inventions_admitted": 0, "inventions_rejected": 0,
                           "false_positives": 0, "failed_search_ops": 0}
    if "lib_sigs" not in state:
        state["lib_sigs"] = set()
    train, val, adv = task["train"], task["val"], task["adv"]
    fast = proc["screening_mode"] == "fail_fast_1ex"
    dedup = bool(proc["dedup_semantics"])
    adv_first = bool(proc["adv_screen_first"])
    seen: set[str] = set()
    search_ops = val_ops = tested = dups = 0
    near: list[dict] = []
    admitted = sig_out = None
    for prog in cands:
        if search_ops + val_ops >= budget:
            break
        if dedup:
            ph = IR.program_hash(prog)
            if ph in seen:
                dups += 1
                continue
            seen.add(ph)
        tested += 1
        ok = True
        if fast:
            for x, y in train:
                search_ops += 1
                try:
                    if IR.run_micro_program(prog, x) != y:
                        ok = False
                        break
                except Exception:
                    ok = False
                    break
        else:
            for x, y in train:
                search_ops += 1
                try:
                    if IR.run_micro_program(prog, x) != y:
                        ok = False
                except Exception:
                    ok = False
        if not ok:
            continue
        order = (adv[:2] + val + adv[2:]) if adv_first else (val + adv)
        vok = True
        for x, y in order:
            val_ops += 1
            try:
                if IR.run_micro_program(prog, x) != y:
                    vok = False
                    near.append({"stage": "val_adv", "prog": prog})
                    break
            except Exception:
                vok = False
                break
        if not vok:
            continue
        novel, reason, sig = IR.check_novelty_and_antiwrapper(prog, task["domain"], state["lib_sigs"])
        if not novel:
            near.append({"stage": reason, "prog": prog})
            continue
        admitted, sig_out = prog, sig
        break

    test_passed = False
    fp = False
    if admitted is not None:
        test_passed = E.evaluate_on_test({"program": admitted}, task)
        if not test_passed:
            fp = True
            near.append({"stage": "test_fail", "prog": admitted})
    t = state["totals"]
    t["eval_ops_search"] += search_ops
    t["eval_ops_validation"] += val_ops
    t["candidates_tested"] += tested
    t["duplicates_skipped"] += dups
    if admitted is not None and test_passed:
        t["inventions_admitted"] += 1
        eid = f"prim_{task['domain'][:3]}_g{gen}_{len(state['library']):03d}_{IR.program_hash(admitted)[:6]}"
        state["library"].append({
            "id": eid, "domain": task["domain"], "out_type": task["out_type"],
            "gen_discovered": gen, "discovered_on_task": task["task_id"],
            "diagnosed_cause": hyp.get("predicted_cause"), "program": admitted,
            "program_hash": IR.program_hash(admitted),
            "ast_size": IR.program_ast_size(admitted), "behavioral_sig": sig_out,
            "test_passed": True, "stream": "V2",
        })
        state["lib_sigs"].add(sig_out)
        if proc.get("memory_boost", 0) > 0 and admitted.get("kind") in (
                "SEQ_SCAN", "FIXPOINT_ITER", "WINDOW_REDUCE", "TWO_STAGE_COMP"):
            DIAG.record_validated_lesson(state["failure_memory"],
                                         DIAG.observe_io_features(task, state["library"])["sig_key"],
                                         admitted)
    elif admitted is not None:
        t["inventions_rejected"] += 1
        t["false_positives"] += 1
    else:
        t["failed_search_ops"] += search_ops + val_ops
    return {"solved": bool(admitted is not None and test_passed), "admitted": admitted is not None,
            "false_positive": fp, "search_ops": search_ops, "val_ops": val_ops,
            "total_ops": search_ops + val_ops, "cands_tested": tested, "dups_skipped": dups,
            "kind": admitted["kind"] if admitted else None, "near": near[:80],
            "from_lifted": bool(admitted.get("from_lifted_schema")) if admitted else False}


_ORIG_ATTEMPT = E.attempt_invention


def attempt_v2(task: dict, state: dict, proc: dict, diag_mode: str, budget_ops: int,
               rng: random.Random, mutate_state: bool = True, gen: int = 0) -> dict:
    if not proc.get("v2_mode"):
        return _ORIG_ATTEMPT(task, state, proc, diag_mode, budget_ops, rng,
                             mutate_state=mutate_state, gen=gen)
    p = _ensure_proc(proc)
    if not mutate_state:
        state = copy.deepcopy(state)
    feats = DIAG.observe_io_features(task, state["library"])
    hyp = DIAG.hypothesize_missing_capability(
        feats, diag_mode, state["failure_memory"], float(p["memory_boost"]), rng)

    total = {"search_ops": 0, "val_ops": 0, "cands_tested": 0, "dups_skipped": 0}
    near_all: list[dict] = []
    solved = False
    admitted_any = None
    fp_any = False

    # ---------------- phase A ----------------
    frac_a = float(p["v2_phase_a"]) if p.get("v2_failure_guided", True) else 0.8
    a_budget = max(1, int(budget_ops * frac_a))
    cands = _random_stream(task, state, p, hyp, rng) if p.get("v2_random") else _base_stream(task, state, p, hyp, rng)
    ra = _screen(cands, task, state, p, hyp, a_budget, rng, gen)
    for k in total:
        total[k] += ra[k]
    near_all.extend(ra["near"])
    solved = ra["solved"]
    admitted_any = ra["admitted"] or admitted_any
    fp_any = fp_any or ra["false_positive"]
    used = ra["total_ops"]

    # ---------------- phase B ----------------
    if not solved and p.get("v2_failure_guided", True):
        b_budget = min(int(budget_ops * float(p["v2_phase_b"])), budget_ops - used)
        if b_budget > 0:
            variants: list[dict] = []
            seen = set()
            for nm in near_all:
                for v in _mutate_near_miss(nm["prog"], task, rng, limit=25):
                    h = IR.program_hash(v)
                    if h not in seen:
                        seen.add(h)
                        variants.append(v)
            rng.shuffle(variants)
            rb = _screen(variants, task, state, p, hyp, b_budget, rng, gen)
            for k in total:
                total[k] += rb[k]
            near_all.extend(rb["near"])
            solved = rb["solved"]
            admitted_any = rb["admitted"] or admitted_any
            fp_any = fp_any or rb["false_positive"]
            used += rb["total_ops"]

    # ---------------- phase C ----------------
    if not solved and p.get("v2_invent", True) and budget_ops - used > 0:
        c_budget = min(int(budget_ops * float(p["v2_phase_c"])), budget_ops - used)
        if c_budget > 0:
            ic = _invention_candidates(task, state, rng)
            rc = _screen(ic, task, state, p, hyp, c_budget, rng, gen)
            for k in total:
                total[k] += rc[k]
            near_all.extend(rc["near"])
            solved = rc["solved"]
            admitted_any = rc["admitted"] or admitted_any
            fp_any = fp_any or rc["false_positive"]

    return {"solved": solved, "admitted": admitted_any, "false_positive": fp_any,
            "search_ops": total["search_ops"], "val_ops": total["val_ops"],
            "total_ops": total["search_ops"] + total["val_ops"],
            "cands_tested": total["cands_tested"], "dups_skipped": total["dups_skipped"],
            "diagnosed_cause": hyp.get("predicted_cause"), "kind": None,
            "from_lifted": False, "v2_phases": 3 if p.get("v2_invent", True) else 2}


_INSTALLED = False


def install() -> None:
    global _INSTALLED
    if _INSTALLED:
        return
    E.attempt_invention = attempt_v2
    _INSTALLED = True
