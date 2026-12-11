"""Phase 7: genuine second-order RSI test.

Question: does the *process of discovering improvements* become measurably more
capable across generations, beyond (a) a frozen procedure, (b) a single
one-shot improvement, and (c) random procedure drift?

Design
  gen 1..G : discover on fresh dev tasks, accumulate object knowledge
             measure process capability on FRESH probe tasks with an EMPTY
             library and NO inherited registry (so object knowledge cannot
             explain the score)
  gens 2,4,6: meta-level search over discovery-profile levers, evaluated on
             independent fresh probe tasks; adoption uses a fixed rule
Arms
  FROZEN      no meta changes
  SINGLE      one meta improvement, then frozen
  RECURSIVE   meta improvement at every scheduled generation
  RANDOM      random valid profile drift
  HUMAN       human-designed static procedure
  AI_SG       HDA-1 AI-designed static procedure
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
from cain.ksr81r import domains as D, engine as E, meta as M
from cain.rsi42 import experiment as EX
from cain.rsi42 import inventor as INV

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")
OUT.mkdir(exist_ok=True)

PROFILE_LEVERS = {
    "v2_phase_a": [0.45, 0.55, 0.65],
    "v2_phase_b": [0.15, 0.25, 0.35],
    "v2_phase_c": [0.10, 0.20, 0.30],
    "v2_invent": [False, True],
    "v2_failure_guided": [False, True],
    "diag_prior_strength": [0.25, 0.65, 0.85],
    "virt_k": [4, 8, 16],
}

BASE_PROFILES = {
    "FROZEN": dict(EX.V2),
    "SINGLE": dict(EX.V2),
    "RECURSIVE": dict(EX.V2),
    "RANDOM": dict(EX.V2),
    "HUMAN": dict(EX.HUMAN),
    "AI_SG": dict(EX.AI_SG),
}
META_ARMS = ("SINGLE", "RECURSIVE", "RANDOM")


def _state(proc):
    s = E.fresh_state("HUMAN_DESIGNED_META")
    s["meta_proc"] = copy.deepcopy(proc)
    s["library"], s["lib_sigs"] = [], set()
    s["lifted_schemas"], s["schema_keys"] = [], set()
    s["failure_memory"] = {}
    return s


def _eval_empty(proc, tasks, seed, gen, registry: bool) -> dict:
    INV.load_registry(EX.load_registry() if registry else [])
    stt = _state(proc)
    solved, ops, fps = [], [], 0
    for t in tasks:
        r = E.attempt_invention(t, stt, proc, "full", E.BASE_EVAL_BUDGET * 6,
                                random.Random(f"rsi|probe|{seed}|{gen}|{t['task_id']}"),
                                mutate_state=False, gen=gen)
        solved.append(1.0 if r["solved"] else 0.0)
        ops.append(float(r["total_ops"]))
        fps += int(r["false_positive"])
    return {"solved": solved, "mean_solve": st.fmean(solved) if solved else 0.0,
            "mean_ops": st.fmean(ops) if ops else 0.0, "false_positives": fps}


def _probe_tasks(seed, gen, n=8):
    rng = random.Random(f"rsi42|process_probe|{seed}|{gen}")
    out = []
    doms = list(E.TRAIN_DOMAINS) + [E.TRANSFER_DOMAIN]
    for i in range(n):
        dom = doms[i % len(doms)]
        pool = [t for t in D.TASKS_BY_DOMAIN[dom] if t["tier"] >= 3]
        rng.shuffle(pool)
        out.append(D.build_task_instance(pool[0]["id"], seed + 800000 + gen * 100,
                                         f"process_probe_g{gen}"))
    return out


def _propose(proc, rng, rejected):
    levers = list(PROFILE_LEVERS)
    rng.shuffle(levers)
    out = []
    for lever in levers:
        cur = proc.get(lever)
        vals = [v for v in PROFILE_LEVERS[lever] if v != cur]
        if not vals:
            continue
        val = rng.choice(vals)
        key = f"{lever}={val}"
        if key in rejected:
            continue
        c = copy.deepcopy(proc)
        c[lever] = val
        out.append({"lever": lever, "value": val, "key": key, "proc": c})
        if len(out) >= 4:
            break
    return out


def run(seed: int, arm: str, gens: int = 8) -> dict:
    proc = copy.deepcopy(BASE_PROFILES[arm])
    INV.load_registry(EX.load_registry() if proc.get("v2_mode") else [])
    state = _state(proc)
    rejected: set[str] = set()
    rows = []
    adopted_once = False
    total_ops = 0
    for gen in range(1, gens + 1):
        cur = E.draw_generation_curriculum(seed, gen, gens)
        for task in cur["dev"]:
            m, o = E.try_solve_with_existing(task, state["library"])
            total_ops += o
            if m is not None and E.evaluate_on_test(m, task):
                continue
            r = E.attempt_invention(task, state, proc, "full", E.BASE_EVAL_BUDGET * 6,
                                    random.Random(f"rsi|dev|{seed}|{gen}|{task['task_id']}"),
                                    mutate_state=True, gen=gen)
            total_ops += r["total_ops"]
        fresh_solved = 0
        for task in cur["fresh"]:
            m, o = E.try_solve_with_existing(task, state["library"])
            total_ops += o
            if m is not None and E.evaluate_on_test(m, task):
                fresh_solved += 1
                continue
            r = E.attempt_invention(task, state, proc, "full", E.BASE_EVAL_BUDGET * 6,
                                    random.Random(f"rsi|fresh|{seed}|{gen}|{task['task_id']}"),
                                    mutate_state=False, gen=gen)
            total_ops += r["total_ops"]
            if r["solved"]:
                fresh_solved += 1
        proc_probe = _eval_empty(proc, _probe_tasks(seed, gen), seed, gen, registry=False)

        meta = None
        if arm in META_ARMS and gen in (2, 4, 6) and gen < gens:
            if arm == "SINGLE" and adopted_once:
                meta = {"adopted": None, "reason": "single_generation_already_used"}
            elif arm == "RANDOM":
                lever = random.Random(f"rsi|rand|{seed}|{gen}").choice(list(PROFILE_LEVERS))
                vals = [v for v in PROFILE_LEVERS[lever] if v != proc.get(lever)]
                if vals:
                    proc = copy.deepcopy(proc)
                    proc[lever] = random.Random(f"rsi|randv|{seed}|{gen}").choice(vals)
                meta = {"adopted": lever, "reason": "random_drift"}
            else:
                probes = _probe_tasks(seed, gen + 500, n=6)
                inc = _eval_empty(proc, probes, seed, gen, registry=True)
                best = None
                evals = []
                for p in _propose(proc, random.Random(f"rsi|meta|{seed}|{gen}"), rejected):
                    c = _eval_empty(p["proc"], probes, seed, gen, registry=True)
                    gain = c["mean_solve"] - inc["mean_solve"]
                    tie_eff = (abs(gain) < 1e-9 and c["mean_ops"] < inc["mean_ops"] * 0.9)
                    adopt = c["false_positives"] == 0 and (gain >= 0.08 or tie_eff)
                    evals.append({"lever": p["lever"], "value": p["value"],
                                  "gain": round(gain, 4), "adopt": bool(adopt)})
                    if adopt and (best is None or gain > best[0]["gain"]):
                        best = (evals[-1], p)
                    if not adopt and gain < -0.01:
                        rejected.add(p["key"])
                meta = {"incumbent": inc["mean_solve"], "evals": evals,
                        "adopted": best[1]["lever"] if best else None}
                if best is not None:
                    proc = copy.deepcopy(best[1]["proc"])
                    adopted_once = True
                    state["meta_proc"] = copy.deepcopy(proc)
        rows.append({"gen": gen, "fresh_solve": fresh_solved / 6.0,
                     "process_solve": round(proc_probe["mean_solve"], 6),
                     "process_ops": round(proc_probe["mean_ops"], 1),
                     "process_fp": proc_probe["false_positives"],
                     "library_size": len(state["library"]),
                     "proc": copy.deepcopy(proc), "meta": meta})
    # final process capability: 20 held-out tasks, empty library, no registry
    rng = random.Random(f"rsi42|final_process|{seed}")
    final_tasks = []
    for i in range(20):
        dom = (list(E.TRAIN_DOMAINS) + [E.TRANSFER_DOMAIN])[i % 4]
        pool = [t for t in D.TASKS_BY_DOMAIN[dom] if t["tier"] >= 3]
        rng.shuffle(pool)
        final_tasks.append(D.build_task_instance(pool[0]["id"], seed + 950000, "final_process"))
    fp = _eval_empty(proc, final_tasks, seed, 999, registry=False)
    # final object-knowledge evaluation on the standard 40 tasks
    M.HUMAN_DESIGNED_PROC.clear()
    M.HUMAN_DESIGNED_PROC.update(proc)
    ev = E.run_arm_for_seed(seed, "HUMAN_DESIGNED_META", gens=gens,
                            base_budget=E.BASE_EVAL_BUDGET * 6)
    return {
        "arm": arm, "seed": seed, "gens": gens,
        "final_process_solve": round(fp["mean_solve"], 6),
        "final_process_ops": round(fp["mean_ops"], 1),
        "final_process_fp": fp["false_positives"],
        "rows": rows,
        "final_all_solve_rate": ev["summary"]["final_all_solve_rate"],
        "transfer_dynamic_rate": ev["summary"]["transfer_dynamic_rate"],
        "inventor_only_solve_rate": ev["summary"]["inventor_only_solve_rate"],
        "inventions_admitted": ev["summary"]["inventions_admitted"],
        "false_positives": ev["summary"]["false_positives"],
        "wall_s": round(ev["wall_s"], 2),
        "trajectory": [r["process_solve"] for r in rows],
    }


def _job(a):
    arm, seed = a
    try:
        return run(seed, arm, gens=8)
    except Exception as e:  # noqa: BLE001
        return {"arm": arm, "seed": seed, "error": f"{type(e).__name__}: {e}"}


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--arms", default="FROZEN,SINGLE,RECURSIVE,RANDOM,HUMAN,AI_SG")
    ap.add_argument("--out", default="RSI_DEV_RESULTS")
    ap.add_argument("--seeds", default="")
    a = ap.parse_args()
    if a.seeds:
        seeds = [int(x) for x in pathlib.Path(a.seeds).read_text().split()]
    else:
        seeds = []
        i = 0
        while len(seeds) < a.n:
            s = int.from_bytes(hashlib.sha256(f"cain42-rsi-dev|rsi|{i}".encode()).digest()[:4],
                               "big") % 90000 + 520000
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
            "final_process_solve": round(st.fmean(r["final_process_solve"] for r in rs), 6),
            "final_all_solve_rate": round(st.fmean(r["final_all_solve_rate"] for r in rs), 6),
            "transfer": round(st.fmean(r["transfer_dynamic_rate"] for r in rs), 6),
            "trajectory_mean": [round(st.fmean(r["trajectory"][g] for r in rs), 4)
                                for g in range(len(rs[0]["trajectory"]))],
            "inventions": round(st.fmean(r["inventions_admitted"] for r in rs), 1),
            "false_positives": sum(r["false_positives"] for r in rs),
        }
    payload = {"schema": "cain42.rsi.second_order.v1",
               "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "seeds": seeds, "arms": arms, "gens": 8,
               "wall_seconds": round(time.time() - t0, 1),
               "summary": summary, "rows": rows}
    (OUT / f"{a.out}.json").write_text(json.dumps(payload, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
