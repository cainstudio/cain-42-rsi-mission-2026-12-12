"""Run the capability-frontier oracle for all benchmark tasks.

Writes CAIN_UNREACHABLE_TASK_ANALYSIS.json (raw) and prints a compact table.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import pathlib
import sys
import time

sys.path.insert(0, "/root/cain-studio-platform")
from cain.rsi42 import ext_ir as X
X.install()
from cain.rsi42 import frontier as F

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")
OUT.mkdir(exist_ok=True)


def job(tid: str) -> dict:
    frozen = F.analyse_task(tid, extended=False)
    extended = frozen if frozen["reachable"] else F.analyse_task(tid, extended=True)
    return {"task_id": tid,
            "frozen": frozen,
            "extended": extended,
            "verdict": ("R_FROZEN" if frozen["reachable"] else
                        ("M_EXTENDED" if extended["reachable"] else "D_OUTSIDE"))}


def main() -> None:
    t0 = time.time()
    ids = F.ALL_TASK_IDS
    with mp.get_context("fork").Pool(8) as pool:
        rows = pool.map(job, ids, chunksize=1)
    payload = {
        "schema": "cain42.rsi.frontier.v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "wall_seconds": round(time.time() - t0, 1),
        "seed": 424242,
        "note": ("Exhaustive over the enumerated finite sub-grammar only. "
                 "D_OUTSIDE is relative to this grammar and never means "
                 "mathematically unsolvable."),
        "rows": rows,
    }
    (OUT / "CAIN_UNREACHABLE_TASK_ANALYSIS.json").write_text(json.dumps(payload, indent=1) + "\n")
    for r in rows:
        f, e = r["frozen"], r["extended"]
        print(f"{r['task_id']:38s} {r['verdict']:12s} frozen={f['found_in'] or '-':9s} "
              f"ext={e['found_in'] or '-':9s} kind={e['program_kind'] or '-'}")


if __name__ == "__main__":
    main()
