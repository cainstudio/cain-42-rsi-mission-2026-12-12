"""Exploratory second-order test from a deliberately weak base process.

The preregistered RSI test starts from V2 (which already contains the invention
mechanism), so its meta search has no upward move on the invention lever and no
headroom on a saturated probe.  This exploratory test starts from a weak
profile (no invention, no failure guidance, no registry) and lets an automated
meta-search discover whether to add those mechanisms.

It is NOT confirmatory. It uses development seeds and is labelled exploratory.
"""
from __future__ import annotations

import copy
import hashlib
import json
import multiprocessing as mp
import pathlib
import random
import statistics as st
import sys
import time

sys.path.insert(0, "/root/cain-studio-platform")
from cain.ksr81r import domains as D, engine as E
from cain.rsi42 import experiment as EX
from cain.rsi42 import inventor as INV
from cain.rsi42.rsi_loop import _eval_empty, _state, _probe_tasks

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")

WEAK = dict(EX.V2, v2_invent=False, v2_failure_guided=False,
            v2_phase_a=1.0, v2_phase_b=0.0, v2_phase_c=0.0)

LEVERS = {
    "v2_invent": [False, True],
    "v2_failure_guided": [False, True],
    "v2_phase_a": [0.55, 0.75, 1.0],
    "v2_phase_c": [0.0, 0.2, 0.4],
    "use_registry": [False, True],
    "diag_prior_strength": [0.25, 0.65, 0.85],
    "virt_k": [4, 8, 16],
}


def eval_proc(proc, tasks, seed, gen, use_registry):
    return _eval_empty(proc, tasks, seed, gen, registry=bool(use_registry))


def propose(proc, rng, rejected):
    out = []
    levers = list(LEVERS)
    rng.shuffle(levers)
    for lev in levers:
        cur = proc.get(lev, False)
        vals = [v for v in LEVERS[lev] if v != cur and not (lev == "v2_phase_c" and proc.get("v2_phase_a", 1.0) == 1.0)]
        if not vals:
            continue
        v = rng.choice(vals)
        key = f"{lev}={v}"
        if key in rejected:
            continue
        c = copy.deepcopy(proc)
        c[lev] = v
        if lev == "v2_phase_c" and v and c.get("v2_phase_a", 1.0) == 1.0:
            c["v2_phase_a"] = 0.75
        out.append({"lever": lev, "value": v, "key": key, "proc": c})
        if len(out) >= 5:
            break
    return out


def run(seed, arm, gens=8):
    proc = copy.deepcopy(WEAK)
    state = _state(proc)
    rejected = set()
    rows = []
    adopted_once = False
    for gen in range(1, gens + 1):
        cur = E.draw_generation_curriculum(seed, gen, gens)
        for task in cur["dev"]:
            m, o = E.try_solve_with_existing(task, state["library"])
            if m is not None and E.evaluate_on_test(m, task):
                continue
            E.attempt_invention(task, state, proc, "full", E.BASE_EVAL_BUDGET * 6,
                                random.Random(f"weak|dev|{seed}|{gen}|{task['task_id']}"),
                                mutate_state=True, gen=gen)
        fresh = 0
        for task in cur["fresh"]:
            m, o = E.try_solve_with_existing(task, state["library"])
            if m is not None and E.evaluate_on_test(m, task):
                fresh += 1
                continue
            r = E.attempt_invention(task, state, proc, "full", E.BASE_EVAL_BUDGET * 6,
                                    random.Random(f"weak|fresh|{seed}|{gen}|{task['task_id']}"),
                                    mutate_state=False, gen=gen)
            fresh += int(r["solved"])
        probe = _probe_tasks(seed, gen, n=10)
        p = eval_proc(proc, probe, seed, gen, proc.get("use_registry"))
        meta = None
        if arm in ("SINGLE_WEAK", "RECURSIVE_WEAK") and gen in (2, 4, 6) and gen < gens:
            if arm == "SINGLE_WEAK" and adopted_once:
                meta = {"adopted": None, "reason": "single_used"}
            else:
                probes = _probe_tasks(seed, gen + 700, n=8)
                inc = eval_proc(proc, probes, seed, gen, proc.get("use_registry"))
                best = None
                evs = []
                for cand in propose(proc, random.Random(f"weak|meta|{seed}|{gen}"), rejected):
                    r = eval_proc(cand["proc"], probes, seed, gen, cand["proc"].get("use_registry"))
                    gain = r["mean_solve"] - inc["mean_solve"]
                    eff = abs(gain) < 1e-9 and r["mean_ops"] < inc["mean_ops"] * 0.8
                    ok = r["false_positives"] == 0 and (gain >= 0.125 or eff)
                    evs.append({"lever": cand["lever"], "value": cand["value"],
                                "gain": round(gain, 4), "adopt": bool(ok)})
                    if ok and (best is None or gain > best[0]["gain"]):
                        best = (evs[-1], cand)
                    if not ok and gain < -0.01:
                        rejected.add(cand["key"])
                meta = {"incumbent": inc["mean_solve"], "evals": evs,
                        "adopted": best[1]["lever"] if best else None}
                if best is not None:
                    proc = copy.deepcopy(best[1]["proc"])
                    adopted_once = True
                    state["meta_proc"] = copy.deepcopy(proc)
        rows.append({"gen": gen, "fresh_solve": fresh / 6.0,
                     "process_solve": round(p["mean_solve"], 4),
                     "process_ops": round(p["mean_ops"], 1),
                     "proc": copy.deepcopy(proc), "meta": meta})
    final_tasks = _probe_tasks(seed, 900, n=20)
    fp = eval_proc(proc, final_tasks, seed, 999, proc.get("use_registry"))
    return {"arm": arm, "seed": seed, "final_process_solve": round(fp["mean_solve"], 4),
            "final_process_ops": round(fp["mean_ops"], 1),
            "rows": rows, "final_proc": proc,
            "trajectory": [r["process_solve"] for r in rows]}


def _job(a):
    try:
        return run(a[1], a[0], gens=8)
    except Exception as e:  # noqa: BLE001
        return {"arm": a[0], "seed": a[1], "error": f"{type(e).__name__}: {e}"}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--arms", default="FROZEN_WEAK,SINGLE_WEAK,RECURSIVE_WEAK")
    ap.add_argument("--out", default="RSI_FROM_WEAK_EXPLORATORY.json")
    a = ap.parse_args()
    seeds = []
    i = 0
    while len(seeds) < a.n:
        s = int.from_bytes(hashlib.sha256(f"cain42-rsi-dev|weak|{i}".encode()).digest()[:4],
                           "big") % 90000 + 540000
        if s not in seeds:
            seeds.append(s)
        i += 1
    arms = [x.strip() for x in a.arms.split(",")]
    t0 = time.time()
    with mp.get_context("fork").Pool(8) as pool:
        rows = pool.map(_job, [(arm, s) for arm in arms for s in seeds], chunksize=1)
    by = {}
    for r in rows:
        if "error" not in r:
            by.setdefault(r["arm"], []).append(r)
    summary = {}
    for arm, rs in by.items():
        summary[arm] = {
            "n": len(rs),
            "final_process_solve": round(st.fmean(r["final_process_solve"] for r in rs), 4),
            "trajectory_mean": [round(st.fmean(r["trajectory"][g] for r in rs), 4)
                                for g in range(len(rs[0]["trajectory"]))],
            "adoptions": [r["rows"][-1]["proc"] for r in rs],
        }
    payload = {"schema": "cain42.rsi.from_weak.exploratory.v1",
               "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "seeds": seeds, "arms": arms, "gens": 8,
               "note": "EXPLORATORY, development seeds only. Not part of the frozen confirmatory RSI decision.",
               "wall_seconds": round(time.time() - t0, 1),
               "summary": summary, "rows": rows}
    (OUT / a.out).write_text(json.dumps(payload, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
