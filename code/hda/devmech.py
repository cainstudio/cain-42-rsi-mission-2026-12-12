import json, sys, statistics as st, multiprocessing as mp
sys.path.insert(0, "/root/cain-studio-platform")
from cain.hda import core as C
def job(a):
    name, proc, seed, mult = a
    C.MULT = mult
    return C.run_static((name, proc, seed))
if __name__ == "__main__":
    tag = sys.argv[1]; S = C.dev_seeds(tag, int(sys.argv[2]))
    H = C.HUMAN
    arms = {"HUMAN": (H, 3), "HUMAN_4X": (H, 4),
            "BF_2000": ({**H, "stream_mode": "budget_filled", "two_cap": 2000}, 3),
            "SG_K4": ({**H, "stream_mode": "budget_filled", "two_cap": 2000, "virtual_stage1": True, "virt_k": 4}, 3),
            "SG_K8": ({**H, "stream_mode": "budget_filled", "two_cap": 2000, "virtual_stage1": True, "virt_k": 8}, 3),
            "SG_K16": ({**H, "stream_mode": "budget_filled", "two_cap": 2000, "virtual_stage1": True, "virt_k": 16}, 3)}
    SG = {**H, "stream_mode": "budget_filled", "two_cap": 2000, "virtual_stage1": True, "virt_k": 8}
    arms.update({"SG_K8_M4": (SG, 4), "SG_K8_M6": (SG, 6), "HUMAN_M6": (H, 6), "BF_M6": ({**H, "stream_mode": "budget_filled", "two_cap": 2000}, 6)})
    if len(sys.argv) > 3: arms = {k: arms[k] for k in sys.argv[3].split(",")}
    REF = sys.argv[4] if len(sys.argv) > 4 else "HUMAN"
    jobs = [(n, p, s, m) for n, (p, m) in arms.items() for s in S]
    with mp.get_context("fork").Pool(4, maxtasksperchild=40) as pool: rows = pool.map(job, jobs, chunksize=2)
    json.dump(rows, open(f"/root/cain-studio-platform/artifacts/hda/dev/mech_{tag}.json", "w"))
    by = {}
    for r in rows: by.setdefault(r["name"], {})[r["seed"]] = r
    for n in arms:
        v = list(by[n].values())
        d = [by[n][s]["final_all_solve_rate"] - by[REF][s]["final_all_solve_rate"] for s in S]
        print(f'{n:10s} solve={st.fmean(x["final_all_solve_rate"] for x in v):.4f} ops={st.fmean(x["eval_ops_total"] for x in v):.0f} full_ops={st.fmean(x["full_ops"] for x in v):.0f} tr={st.fmean(x["transfer_dynamic_rate"] for x in v):.3f} fp={sum(x["false_positives"] for x in v)} dHUMAN={st.fmean(d):+.4f} sd={st.stdev(d):.4f}')
