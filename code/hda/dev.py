import json, sys, time, statistics as st, multiprocessing as mp
sys.path.insert(0, "/root/cain-studio-platform")
from cain.hda import core as C
OUT = "/root/cain-studio-platform/artifacts/hda/dev"

def runjobs(jobs, path):
    t = time.time()
    with mp.get_context("fork").Pool(5, maxtasksperchild=50) as p:
        rows = p.map(C.run_static, jobs, chunksize=4)
    json.dump({"wall_s": round(time.time()-t, 1), "rows": rows}, open(path, "w"))
    return rows

def agg(rows):
    d = {}
    for r in rows: d.setdefault(r["name"], []).append(r)
    return {k: {"n": len(v), "solve": st.fmean(x["final_all_solve_rate"] for x in v),
                "ops": st.fmean(x["eval_ops_total"] for x in v),
                "transfer": st.fmean(x["transfer_dynamic_rate"] for x in v),
                "fp": sum(x["false_positives"] for x in v), "proc": v[0]["proc"]} for k, v in d.items()}

if __name__ == "__main__":
    stage = sys.argv[1]
    if stage == "ablate":
        S = C.dev_seeds("ablate", 16)
        rows = runjobs([(n, p, s) for n, p in C.ablations().items() for s in S], f"{OUT}/ablate_rows.json")
    elif stage == "grid":
        S = C.dev_seeds("grid", 8)
        rows = runjobs([(C.proc_key(p), p, s) for p in C.grid() for s in S], f"{OUT}/grid_rows.json")
    elif stage == "shortlist":
        g = agg(json.load(open(f"{OUT}/grid_rows.json"))["rows"])
        hk = C.proc_key(C.HUMAN)
        top = sorted(g, key=lambda k: (-g[k]["solve"], g[k]["ops"]))[:10]
        if hk not in top: top.append(hk)
        S = C.dev_seeds("shortlist", 24)
        rows = runjobs([(k, g[k]["proc"], s) for k in top for s in S], f"{OUT}/shortlist_rows.json")
    a = agg(rows)
    json.dump(a, open(f"{OUT}/{stage}_agg.json", "w"), indent=1)
    for k in sorted(a, key=lambda k: -a[k]["solve"])[:15]:
        print(f'{a[k]["solve"]:.4f} ops={a[k]["ops"]:.0f} tr={a[k]["transfer"]:.3f} fp={a[k]["fp"]} {k}')
