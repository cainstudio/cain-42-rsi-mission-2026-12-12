"""Write flat per-seed ledgers (CSV) for auditability."""
from __future__ import annotations

import csv
import json
import pathlib

REPO = pathlib.Path("/root/cain-studio-platform")
OUT = REPO / "CAIN42_RSI_2026-12-12"


def write(name, rows, fields):
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fields})
    print("wrote", name, len(rows))


def main():
    raw = json.loads((REPO / "artifacts/hda/HDA1_RAW_RESULTS.json").read_text())
    rows = []
    for salt, rs in raw["rows"].items():
        for r in rs:
            rows.append({"salt": salt, **r})
    write("HDA1_SEED_LEDGER.csv", rows,
          ["salt", "name", "seed", "final_all_solve_rate", "final_tier34_solve_rate",
           "transfer_dynamic_rate", "eval_ops_total", "full_ops", "inventions_admitted",
           "false_positives"])

    v2 = []
    for salt in ("A", "B"):
        p = OUT / f"CONFIRM_V2_{salt}.json"
        if not p.exists():
            continue
        for r in json.loads(p.read_text())["rows"]:
            if "error" in r:
                v2.append({"salt": salt, "arm": r["arm"], "seed": r["seed"], "error": r["error"]})
                continue
            v2.append({"salt": salt, "arm": r["arm"], "seed": r["seed"],
                       "final_all_solve_rate": r["final_all_solve_rate"],
                       "final_tier34_solve_rate": r["final_tier34_solve_rate"],
                       "transfer_dynamic_rate": r["transfer_dynamic_rate"],
                       "inventor_only_solve_rate": r["inventor_only_solve_rate"],
                       "full_ops": r["full_ops"], "eval_ops_total": r["eval_ops_total"],
                       "inventions_admitted": r["inventions_admitted"],
                       "false_positives": r["false_positives"],
                       "library_size_final": r["library_size_final"]})
    write("V2_SEED_LEDGER.csv", v2,
          ["salt", "arm", "seed", "final_all_solve_rate", "final_tier34_solve_rate",
           "transfer_dynamic_rate", "inventor_only_solve_rate", "full_ops",
           "eval_ops_total", "inventions_admitted", "false_positives",
           "library_size_final", "error"])

    rp = OUT / "RSI_CONFIRM_RESULTS.json"
    if rp.exists():
        d = json.loads(rp.read_text())
        rr = []
        for salt, sd in d["salts"].items():
            for r in sd["rows"]:
                if "error" in r:
                    rr.append({"salt": salt, "arm": r["arm"], "seed": r["seed"], "error": r["error"]})
                    continue
                rr.append({"salt": salt, "arm": r["arm"], "seed": r["seed"],
                           "final_process_solve": r["final_process_solve"],
                           "final_all_solve_rate": r["final_all_solve_rate"],
                           "transfer_dynamic_rate": r["transfer_dynamic_rate"],
                           "false_positives": r["false_positives"],
                           "trajectory": ";".join(str(x) for x in r["trajectory"])})
        write("RSI_SEED_LEDGER.csv", rr,
              ["salt", "arm", "seed", "final_process_solve", "final_all_solve_rate",
               "transfer_dynamic_rate", "false_positives", "trajectory", "error"])


if __name__ == "__main__":
    main()
