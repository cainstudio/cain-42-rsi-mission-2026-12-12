"""Human-readable second-order RSI analysis (confirmatory + exploratory)."""
from __future__ import annotations

import json
import math
import pathlib
import statistics as st
import time

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"


def load(n):
    p = OUT / n
    return json.loads(p.read_text()) if p.exists() else None


def paired(rows, a, b, key):
    ta = {r["seed"]: r[key] for r in rows if r["arm"] == a and "error" not in r}
    tb = {r["seed"]: r[key] for r in rows if r["arm"] == b and "error" not in r}
    s = sorted(set(ta) & set(tb))
    if len(s) < 2:
        return {"n": len(s)}
    d = [ta[x] - tb[x] for x in s]
    m, sd = st.fmean(d), st.stdev(d)
    se = sd / math.sqrt(len(d))
    return {"n": len(d), "mean": round(m, 4), "ci95": [round(m - 2.093 * se, 4), round(m + 2.093 * se, 4)]}


def main():
    conf = load("RSI_CONFIRM_RESULTS.json")
    weak = load("RSI_FROM_WEAK_EXPLORATORY.json")
    lines = ["# CAIN_SECOND_ORDER_RSI_ANALYSIS", "", f"Status: {STATUS}", ""]
    if conf:
        lines += ["## Preregistered confirmatory test", "",
                  "Operational definition: empty-library, no-registry process capability on fresh",
                  "tier-3/4 probe tasks. Object knowledge cannot explain the score.", ""]
        for salt, sd in conf["salts"].items():
            rows = sd["rows"]
            lines += [f"### Salt {salt}", "",
                      "| Arm | Final process solve | Trajectory (gens) |", "|---|---|---|"]
            for arm in sorted({r["arm"] for r in rows if "error" not in r}):
                rs = [r for r in rows if r["arm"] == arm and "error" not in r]
                traj = [round(st.fmean(r["trajectory"][g] for r in rs), 3)
                        for g in range(len(rs[0]["trajectory"]))]
                lines.append(f"| {arm} | {st.fmean(r['final_process_solve'] for r in rs):.3f} | {traj} |")
            for pair in (("RECURSIVE", "FROZEN"), ("RECURSIVE", "SINGLE"),
                         ("RECURSIVE", "RANDOM")):
                if pair[0] in {r["arm"] for r in rows} and pair[1] in {r["arm"] for r in rows}:
                    p = paired(rows, pair[0], pair[1], "final_process_solve")
                    lines.append(f"- {pair[0]} - {pair[1]}: {p.get('mean'):+} "
                                 f"(95% CI {p.get('ci95')})")
            metas = [r for r in rows if r["arm"] == "RECURSIVE" and "error" not in r]
            adoptions = sum(1 for r in metas for g in r["rows"] if g.get("meta") and g["meta"].get("adopted"))
            lines.append(f"- RECURSIVE meta adoptions across all seeds: **{adoptions}**")
            lines.append("")
        lines += [
            "### Interpretation", "",
            "The confirmatory test is intentionally narrow. If the probe is saturated, or if",
            "the meta search finds no admissible improvement, the result is NOT_SUPPORTED.",
            "That is a ceiling/headroom finding, not proof that second-order improvement is",
            "impossible. Object-level gains are not accepted as RSI evidence.", ""]
    if weak:
        lines += ["## Exploratory test from a weak base (development seeds only)", "",
                  "Base process has no invention, no failure guidance, no registry. An automated",
                  "meta-search may discover those mechanisms. This is exploratory and is NOT part",
                  "of the confirmatory decision.", ""]
        rows = weak["rows"]
        lines += ["| Arm | Final process solve | Trajectory |", "|---|---|---|"]
        for arm in sorted({r["arm"] for r in rows if "error" not in r}):
            rs = [r for r in rows if r["arm"] == arm and "error" not in r]
            traj = [round(st.fmean(r["trajectory"][g] for r in rs), 3)
                    for g in range(len(rs[0]["trajectory"]))]
            lines.append(f"| {arm} | {st.fmean(r['final_process_solve'] for r in rs):.3f} | {traj} |")
        for pair in (("RECURSIVE_WEAK", "FROZEN_WEAK"), ("SINGLE_WEAK", "FROZEN_WEAK")):
            if pair[0] in {r["arm"] for r in rows} and pair[1] in {r["arm"] for r in rows}:
                p = paired(rows, pair[0], pair[1], "final_process_solve")
                lines.append(f"- {pair[0]} - {pair[1]}: {p.get('mean'):+} (95% CI {p.get('ci95')})")
        lines += ["", "If an adoption exists, the record of which lever was adopted is in the",
                  "`rows[*].rows[*].meta` fields of `RSI_FROM_WEAK_EXPLORATORY.json`.", ""]
    (OUT / "CAIN_SECOND_ORDER_RSI_ANALYSIS.md").write_text("\n".join(lines) + "\n")
    print("wrote RSI analysis")


if __name__ == "__main__":
    main()
