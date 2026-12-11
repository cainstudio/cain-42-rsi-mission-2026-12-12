"""Parallel runner for compute-matched discovery-stream comparisons."""
from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import pathlib
import statistics as st
import sys
import time

sys.path.insert(0, "/root/cain-studio-platform")
from cain.rsi42 import experiment as EX

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")
OUT.mkdir(exist_ok=True)


def dev_seeds(n: int = 12, tag: str = "v2") -> list[int]:
    out, i = [], 0
    while len(out) < n:
        s = int.from_bytes(hashlib.sha256(f"cain42-rsi-dev|{tag}|{i}".encode()).digest()[:4],
                           "big") % 90000 + 500000
        if s not in out:
            out.append(s)
        i += 1
    return out


def _job(args):
    arm, seed = args
    try:
        return EX.run_one(arm, seed, gens=10)
    except Exception as e:  # noqa: BLE001
        return {"arm": arm, "seed": seed, "error": f"{type(e).__name__}: {e}"}


def summarize(rows: list[dict], arms: list[str]) -> dict:
    by = {}
    for r in rows:
        if "error" in r:
            by.setdefault(r["arm"], []).append(r)
            continue
        by.setdefault(r["arm"], []).append(r)
    out = {}
    for a in arms:
        rs = [r for r in by.get(a, []) if "error" not in r]
        if not rs:
            out[a] = {"n": 0, "errors": len(by.get(a, []))}
            continue
        f = lambda k: st.fmean(r[k] for r in rs)
        out[a] = {
            "n": len(rs), "errors": len(by.get(a, [])) - len(rs),
            "final_all_solve_rate": round(f("final_all_solve_rate"), 6),
            "final_tier34_solve_rate": round(f("final_tier34_solve_rate"), 6),
            "transfer_dynamic_rate": round(f("transfer_dynamic_rate"), 6),
            "inventor_only_solve_rate": round(f("inventor_only_solve_rate"), 6),
            "full_ops": round(f("full_ops"), 1),
            "eval_ops_total": round(f("eval_ops_total"), 1),
            "inventions_admitted": round(f("inventions_admitted"), 2),
            "false_positives": sum(r["false_positives"] for r in rs),
            "capability_per_1k_full_ops": round(1000 * f("final_all_solve_rate") / max(1, f("full_ops")), 5),
            "late_fresh_solve": round(f("late_fresh_solve"), 6),
            "compounding_delta": round(f("compounding_delta"), 6),
        }
    return out


def paired(rows: list[dict], treat: str, ctrl: str, metric: str) -> dict:
    t = {r["seed"]: r[metric] for r in rows if r["arm"] == treat and "error" not in r}
    c = {r["seed"]: r[metric] for r in rows if r["arm"] == ctrl and "error" not in r}
    seeds = sorted(set(t) & set(c))
    if len(seeds) < 2:
        return {"n": len(seeds)}
    d = [t[s] - c[s] for s in seeds]
    m, sd = st.fmean(d), st.stdev(d)
    se = sd / (len(d) ** 0.5)
    return {"n": len(d), "mean": round(m, 6), "sd": round(sd, 6),
            "ci95": [round(m - 2.201 * se, 6), round(m + 2.201 * se, 6)],
            "t": round(m / se, 3) if se else None}


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="dev")
    ap.add_argument("--seeds", default="")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--arms", default="HUMAN,AI_SG,V2_FULL,V2_NO_INVENT,V2_NO_ADAPT,V2_NO_REGISTRY,RANDOM")
    ap.add_argument("--out", default="DEV_RESULTS")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()

    if a.seeds:
        seeds = [int(x) for x in pathlib.Path(a.seeds).read_text().split()]
    else:
        seeds = dev_seeds(a.n)
    arms = [x.strip() for x in a.arms.split(",") if x.strip()]
    jobs = [(arm, s) for arm in arms for s in seeds]
    t0 = time.time()
    with mp.get_context("fork").Pool(a.workers) as pool:
        rows = pool.map(_job, jobs, chunksize=1)
    payload = {"schema": "cain42.rsi.v2.comparison.v1",
               "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "set": a.set, "seeds": seeds, "arms": arms,
               "wall_seconds": round(time.time() - t0, 1),
               "summary": summarize(rows, arms), "rows": rows}
    (OUT / f"{a.out}.json").write_text(json.dumps(payload, indent=1) + "\n")
    print(json.dumps(payload["summary"], indent=1))
    for pair in [("V2_FULL", "AI_SG"), ("V2_FULL", "HUMAN"), ("V2_FULL", "V2_NO_INVENT"),
                 ("V2_FULL", "V2_NO_ADAPT"), ("V2_FULL", "V2_NO_REGISTRY"),
                 ("AI_SG", "HUMAN")]:
        if pair[0] in arms and pair[1] in arms:
            print(pair, paired(rows, pair[0], pair[1], "final_all_solve_rate"))


if __name__ == "__main__":
    main()
