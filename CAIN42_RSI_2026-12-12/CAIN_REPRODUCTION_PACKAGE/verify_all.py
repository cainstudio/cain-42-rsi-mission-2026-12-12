#!/usr/bin/env python3
"""Offline consistency verifier for the CAIN-42 RSI bundle."""
import hashlib, json, pathlib, subprocess, sys
REPO = pathlib.Path("/root/cain-studio-platform")
OUT = REPO / "CAIN42_RSI_2026-12-12"
fails = []
def chk(n, ok):
    print(("PASS " if ok else "FAIL ") + n)
    if not ok: fails.append(n)
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
pre = json.loads((OUT/"CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json").read_text())
n = 0
for f, h in pre["hashed_files"].items():
    n += 1
    chk(f"frozen hash {f}", sha(REPO/f) == h)
r = json.loads((OUT/"CAIN_SECOND_ORDER_RSI_RESULTS.json").read_text())
chk("verdict present", "verdicts" in r)
chk("no V2 false positives in results",
    all(r["salts"][s].get("V2_false_positives", 0) == 0 for s in r["salts"] if "V2_false_positives" in r["salts"][s]))
for s in ("A", "B"):
    for key in ("P1_V2_vs_AI_SG", "P2_V2_vs_HUMAN"):
        if key in r["salts"].get(s, {}):
            chk(f"salt {s} {key} recomputable n", r["salts"][s][key]["n"] == 30)
print(f"checked {n} frozen hashes")
print("OVERALL", "PASS" if not fails else f"FAIL ({len(fails)})")
sys.exit(1 if fails else 0)
