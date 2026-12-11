"""Per-task outcomes for every benchmark task, every arm, with empty library.

This is a one-shot capability measurement: each task instance is attempted once
under the arm's standard per-attempt budget with no inherited object library.
It is used to separate search failure (A) from representation failure (B/C/D)
and to record raw task-level outcomes for the deliverables.
"""
from __future__ import annotations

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

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")
OUT.mkdir(exist_ok=True)


def _job(args):
    arm, sid, task_id = args
    proc = dict(EX.ARMS[arm]["proc"])
    INV.load_registry(EX.load_registry() if EX.ARMS[arm]["registry"] else [])
    task = D.build_task_instance(task_id, sid, "per_task")
    stt = E.fresh_state("HUMAN_DESIGNED_META")
    stt["meta_proc"] = proc
    r = E.attempt_invention(task, stt, proc, "full", E.BASE_EVAL_BUDGET * 6,
                            random.Random(f"pertask|{arm}|{sid}|{task_id}"),
                            mutate_state=False, gen=99)
    return {"arm": arm, "seed": sid, "task_id": task_id,
            "domain": task["domain"], "tier": task["tier"], "out_type": task["out_type"],
            "solved": bool(r["solved"]), "false_positive": bool(r["false_positive"]),
            "ops": r["total_ops"], "cands": r["cands_tested"]}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="424242,555001,555002,555003,555004")
    ap.add_argument("--arms", default="HUMAN,AI_SG,V2_FULL,V2_NO_INVENT")
    ap.add_argument("--out", default="CAIN_PER_TASK_OUTCOMES.json")
    a = ap.parse_args()
    seeds = [int(x) for x in a.seeds.split(",")]
    arms = [x.strip() for x in a.arms.split(",")]
    jobs = [(arm, s, t["id"]) for arm in arms for s in seeds for t in D.TASK_SPECS]
    t0 = time.time()
    with mp.get_context("fork").Pool(4) as pool:
        rows = pool.map(_job, jobs, chunksize=2)
    by = {}
    for r in rows:
        by.setdefault(r["task_id"], {}).setdefault(r["arm"], []).append(r)
    tasks = {}
    for tid, armsd in by.items():
        tasks[tid] = {}
        for arm, rs in armsd.items():
            tasks[tid][arm] = {
                "n": len(rs), "solve_rate": round(st.fmean(x["solved"] for x in rs), 4),
                "mean_ops": round(st.fmean(x["ops"] for x in rs), 1),
                "false_positives": sum(x["false_positive"] for x in rs),
            }
    payload = {"schema": "cain42.rsi.per_task.v1",
               "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "seeds": seeds, "arms": arms, "rows": rows, "tasks": tasks,
               "wall_seconds": round(time.time() - t0, 1)}
    (OUT / a.out).write_text(json.dumps(payload, indent=1) + "\n")
    for tid in tasks:
        print(tid, {arm: tasks[tid][arm]["solve_rate"] for arm in arms})


if __name__ == "__main__":
    main()
