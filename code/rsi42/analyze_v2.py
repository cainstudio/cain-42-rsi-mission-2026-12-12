"""Analysis for compute-matched V2 comparisons and cross-domain transfer."""
from __future__ import annotations

import json
import math
import pathlib
import statistics as st
import sys

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")
TQ = {11: 2.201, 19: 2.093, 29: 2.045, 39: 2.023, 49: 2.010}


def paired(rows, treat, ctrl, metric):
    t = {r["seed"]: r[metric] for r in rows if r["arm"] == treat and "error" not in r}
    c = {r["seed"]: r[metric] for r in rows if r["arm"] == ctrl and "error" not in r}
    seeds = sorted(set(t) & set(c))
    if len(seeds) < 2:
        return {"n": len(seeds)}
    d = [t[s] - c[s] for s in seeds]
    m, sd = st.fmean(d), st.stdev(d)
    se = sd / math.sqrt(len(d))
    q = TQ.get(len(d) - 1, 1.96)
    return {"n": len(d), "mean": round(m, 6), "sd": round(sd, 6), "se": round(se, 6),
            "ci95": [round(m - q * se, 6), round(m + q * se, 6)],
            "t": round(m / se, 3) if se else None,
            "p_one_sided": (0.5 * math.erfc((m / se) / math.sqrt(2))) if se else None}


def summarize(rows, arms):
    by = {}
    for r in rows:
        if "error" not in r:
            by.setdefault(r["arm"], []).append(r)
    out = {}
    for a in arms:
        rs = by.get(a, [])
        if not rs:
            continue
        f = lambda k: st.fmean(r[k] for r in rs)
        out[a] = {
            "n": len(rs),
            "final_all_solve_rate": round(f("final_all_solve_rate"), 6),
            "final_tier34_solve_rate": round(f("final_tier34_solve_rate"), 6),
            "transfer_dynamic_rate": round(f("transfer_dynamic_rate"), 6),
            "inventor_only_solve_rate": round(f("inventor_only_solve_rate"), 6),
            "full_ops": round(f("full_ops"), 1),
            "eval_ops_total": round(f("eval_ops_total"), 1),
            "capability_per_1k_full_ops": round(1000 * f("final_all_solve_rate") / max(1, f("full_ops")), 5),
            "inventions_admitted": round(f("inventions_admitted"), 2),
            "false_positives": sum(r["false_positives"] for r in rs),
            "library_size_final": round(f("library_size_final"), 1),
        }
    return out


def analyze(salt_files: dict[str, pathlib.Path], arms: list[str], out_name: str) -> dict:
    payload = {"schema": "cain42.rsi.compute_matched.v1", "salts": {}}
    for salt, path in salt_files.items():
        if not path.exists():
            payload["salts"][salt] = {"missing": str(path)}
            continue
        rows = json.loads(path.read_text())["rows"]
        s = summarize(rows, arms)
        comps = {}
        pairs = [(a, b) for a in arms for b in arms if a != b]
        for a, b in pairs:
            comps[f"{a}_vs_{b}"] = paired(rows, a, b, "final_all_solve_rate")
        xfer = {f"{a}_vs_{b}": paired(rows, a, b, "transfer_dynamic_rate")
                for a, b in pairs}
        payload["salts"][salt] = {"summary": s, "paired": comps, "transfer_paired": xfer}
    (OUT / out_name).write_text(json.dumps(payload, indent=1) + "\n")
    return payload


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="+", required=True)
    ap.add_argument("--arms", default="HUMAN,AI_SG,AI_BF,V2_FULL,V2_NO_INVENT,V2_NO_ADAPT,V2_NO_REGISTRY,V2_NO_DIAG,RANDOM,AI_FROZEN_STREAM")
    ap.add_argument("--out", default="CAIN_COMPUTE_MATCHED_COMPARISONS.json")
    a = ap.parse_args()
    files = {}
    for f in a.files:
        p = pathlib.Path(f)
        files[p.stem] = p
    d = analyze(files, [x.strip() for x in a.arms.split(",")], a.out)
    print(json.dumps(d, indent=1))
