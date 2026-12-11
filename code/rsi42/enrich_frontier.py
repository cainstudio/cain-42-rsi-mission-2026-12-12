"""Enrich the frontier JSON with one-shot search outcomes and invention unlock."""
from __future__ import annotations

import json
import pathlib

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")


def main():
    f = json.loads((OUT / "CAIN_UNREACHABLE_TASK_ANALYSIS.json").read_text())
    pt = json.loads((OUT / "CAIN_PER_TASK_OUTCOMES.json").read_text()) if (OUT / "CAIN_PER_TASK_OUTCOMES.json").exists() else {}
    val = json.loads((OUT / "CAIN_PRIMITIVE_VALIDATION_RESULTS.json").read_text())
    unlock = val.get("unlock", {})
    tasks = pt.get("tasks", {})
    classes = {"A_search_failure": [], "R_found": [], "M_missing_primitive": [],
               "C_outside_frozen_architecture": [], "D_outside_all_programs": []}
    for r in f["rows"]:
        tid = r["task_id"]
        rate = tasks.get(tid, {}).get("V2_FULL", {}).get("solve_rate")
        r["v2_one_shot_solve_rate"] = rate
        if not r["frozen"]["reachable"]:
            classes["C_outside_frozen_architecture"].append(tid)
        if tid in unlock:
            r["invention_unlock"] = unlock[tid]
            classes["M_missing_primitive"].append(tid)
        elif not r["frozen"]["reachable"]:
            pass
        elif rate is not None and rate < 0.5:
            classes["A_search_failure"].append(tid)
        else:
            classes["R_found"].append(tid)
    f["classification"] = classes
    f["classification_note"] = ("A = witness exists but one-shot V2 search often fails; "
                                "M = only reachable after invention; C = outside frozen architecture; "
                                "D = no task is demonstrably outside every finite program.")
    (OUT / "CAIN_UNREACHABLE_TASK_ANALYSIS.json").write_text(json.dumps(f, indent=1) + "\n")
    print(json.dumps(classes, indent=1))


if __name__ == "__main__":
    main()
