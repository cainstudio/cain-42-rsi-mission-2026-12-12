"""Phase 2: component ablations and interactions for the human-designed procedure.

Four named components: fail-fast screening, semantic dedup, adversarial-screen-
first, diagnostic prior.  Single, pairwise and full-interaction ablations are run
on fresh development seeds with full-ledger compute accounting.
"""
from __future__ import annotations

import hashlib
import itertools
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
HUMAN = dict(EX.HUMAN)
DEFAULT = {"screening_mode": "full_eval", "dedup_semantics": False,
           "diag_prior_strength": 0.25, "memory_boost": 0.0,
           "use_lifted_schemas": False, "compose_budget_frac": 0.15,
           "adv_screen_first": False}
COMPONENTS = {
    "screening": ("screening_mode", "full_eval"),
    "dedup": ("dedup_semantics", False),
    "adv": ("adv_screen_first", False),
    "diag": ("diag_prior_strength", 0.25),
}


def dev_seeds(n: int = 16) -> list[int]:
    out, i = [], 0
    while len(out) < n:
        s = int.from_bytes(hashlib.sha256(f"cain42-rsi-dev|ablate|{i}".encode()).digest()[:4],
                           "big") % 90000 + 500000
        if s not in out:
            out.append(s)
        i += 1
    return out


def arms() -> dict[str, dict]:
    a = {"HUMAN": dict(HUMAN), "DEFAULT": dict(DEFAULT)}
    names = list(COMPONENTS)
    for r in (1, 2, 3, 4):
        for combo in itertools.combinations(names, r):
            p = dict(HUMAN)
            for c in combo:
                k, v = COMPONENTS[c]
                p[k] = v
            a["minus_" + "_".join(combo)] = p
    return a


def _job(args):
    name, proc, seed = args
    try:
        return EX.run_proc_static(name, proc, seed, mult=6)
    except Exception as e:  # noqa: BLE001
        return {"arm": name, "seed": seed, "error": f"{type(e).__name__}: {e}"}


def main() -> None:
    seeds = dev_seeds(16)
    A = arms()
    jobs = [(n, p, s) for n, p in A.items() for s in seeds]
    t0 = time.time()
    with mp.get_context("fork").Pool(16) as pool:
        rows = pool.map(_job, jobs, chunksize=1)
    by = {}
    for r in rows:
        if "error" not in r:
            by.setdefault(r["arm"], []).append(r)
    base = by["HUMAN"]
    base_solve = st.fmean(r["final_all_solve_rate"] for r in base)
    base_ops = st.fmean(r["full_ops"] for r in base)
    attr = {}
    for n, rs in by.items():
        solve = st.fmean(r["final_all_solve_rate"] for r in rs)
        ops = st.fmean(r["full_ops"] for r in rs)
        attr[n] = {
            "n": len(rs), "solve": round(solve, 6), "delta_solve_vs_HUMAN": round(solve - base_solve, 6),
            "full_ops": round(ops, 1), "delta_ops_pct": round(100 * (ops - base_ops) / base_ops, 2),
            "transfer": round(st.fmean(r["transfer_dynamic_rate"] for r in rs), 6),
            "tier34": round(st.fmean(r["final_tier34_solve_rate"] for r in rs), 6),
            "false_positives": sum(r["false_positives"] for r in rs),
        }
    payload = {"schema": "cain42.rsi.component_ablations.v1",
               "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "seeds": seeds, "components": {k: list(v) for k, v in COMPONENTS.items()},
               "human_baseline": {"solve": round(base_solve, 6), "full_ops": round(base_ops, 1)},
               "attribution": attr, "rows": rows,
               "wall_seconds": round(time.time() - t0, 1)}
    (OUT / "HDA1_COMPONENT_ABLATIONS.json").write_text(json.dumps(payload, indent=1) + "\n")
    for n in sorted(attr, key=lambda x: -attr[x]["solve"]):
        a = attr[n]
        print(f"{n:48s} solve={a['solve']:.4f} d={a['delta_solve_vs_HUMAN']:+.4f} ops%={a['delta_ops_pct']:+.1f} fp={a['false_positives']}")


if __name__ == "__main__":
    main()
