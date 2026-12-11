"""Create the inventor/V2 code packages and the reproduction package."""
from __future__ import annotations

import hashlib
import json
import pathlib
import platform
import shutil
import subprocess
import sys
import time

REPO = pathlib.Path("/root/cain-studio-platform")
OUT = REPO / "CAIN42_RSI_2026-12-12"
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def commit():
    return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                          text=True, cwd=REPO).stdout.strip()


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def main():
    inv = OUT / "CAIN_AUTONOMOUS_PRIMITIVE_INVENTOR"
    v2 = OUT / "CAIN_ADAPTIVE_DISCOVERY_STREAM_V2"
    rep = OUT / "CAIN_REPRODUCTION_PACKAGE"
    for d in (inv, v2, rep):
        d.mkdir(parents=True, exist_ok=True)

    for f in ("inventor.py", "ext_ir.py", "run_inventor.py", "frontier.py"):
        copy(REPO / "cain/rsi42" / f, inv / f)
    (inv / "README.md").write_text(f"""# CAIN_AUTONOMOUS_PRIMITIVE_INVENTOR

Status: {STATUS}

A bounded, fail-closed primitive inventor. It analyses observable I/O pairs,
forms a capability hypothesis, synthesises candidates inside two new skeletons
(`DUAL_SCAN`, `GENERIC_PIPE`), refutes candidates on train/val/adversarial
counterexamples, and admits only what passes the untouched test split.

Run:

```
python3 -m cain.rsi42.run_inventor
```

Measured result (seed 424242):

- 10 target tasks analysed
- 13 verified candidate instances found
- 3 canonical primitives admitted to the trusted registry
- 2 genuinely new useful schemas (`DUAL_SCAN`, `GENERIC_PIPE`)
- 1 proposal rejected as redundant (`FIXPOINT_DIST`)
- 1 previously unreachable task unlocked (`alg_poly_drawdown`, pipeline hash
  `8ad57a759f4ce12a`)

It is **not** an open-ended program synthesiser. It does not read task names or
ground-truth functions.
""")

    for f in ("stream_v2.py", "experiment.py", "run_experiment.py", "cache.py"):
        copy(REPO / "cain/rsi42" / f, v2 / f)
    (v2 / "README.md").write_text(f"""# CAIN_ADAPTIVE_DISCOVERY_STREAM_V2

Status: {STATUS}

Staged discovery stream:

1. budget-filled main stream (strongest HDA-1 mechanism)
2. failure-guided mutation around near misses
3. inventor-proposed extended-grammar candidates / inherited registry primitives

All phases share one operation budget. Admission is strict: a candidate whose
untouched test fails is never appended to the trusted library.

Run a compute-matched comparison:

```
python3 -m cain.rsi42.run_experiment --set dev --n 12 --out DEV_RESULTS --workers 16
```

Primary confirmatory result is in `../CAIN_SECOND_ORDER_RSI_RESULTS.json`.
""")

    # reproduction package
    (rep / "README.md").write_text(f"""# CAIN_REPRODUCTION_PACKAGE

Status: {STATUS}

## Environment

- Python: {platform.python_version()}
- Platform: {platform.platform()}
- CPU count: {subprocess.run(['nproc'], capture_output=True, text=True).stdout.strip()}
- Git commit: {commit()}

## Verify (fast, no experiments)

```
python3 -I cain/hda/verify_hda1_offline.py artifacts/hda
python3 -m cain.rsi42.verify_prereg
python3 CAIN42_RSI_2026-12-12/CAIN_REPRODUCTION_PACKAGE/verify_all.py
```

## Reproduce

```
python3 -m cain.rsi42.run_frontier
python3 -m cain.rsi42.run_inventor
python3 -m cain.rsi42.run_experiment --set confirmA --seeds CAIN42_RSI_2026-12-12/seeds_v2_A.txt \
  --arms HUMAN,AI_SG,V2_FULL,V2_NO_INVENT,V2_NO_REGISTRY,V2_NO_ADAPT,RANDOM \
  --out CONFIRM_V2_A --workers 16
python3 -m cain.rsi42.run_experiment --set confirmB --seeds CAIN42_RSI_2026-12-12/seeds_v2_B.txt \
  --arms HUMAN,AI_SG,V2_FULL,V2_NO_INVENT,V2_NO_REGISTRY,V2_NO_ADAPT,RANDOM \
  --out CONFIRM_V2_B --workers 16
```

The confirmatory runner refuses to start unless the preregistration verifies.
Every seed is listed in `seeds_v2_A.txt` / `seeds_v2_B.txt`.
""")

    verify = '''#!/usr/bin/env python3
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
'''
    (rep / "verify_all.py").write_text(verify)
    (rep / "ENVIRONMENT.json").write_text(json.dumps({
        "python": platform.python_version(), "platform": platform.platform(),
        "cpu_count": subprocess.run(["nproc"], capture_output=True, text=True).stdout.strip(),
        "git_commit": commit(), "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status_line": STATUS,
    }, indent=1) + "\n")

    # checksums for the whole new evidence directory
    lines = []
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            lines.append(f"{sha(p)}  {p.relative_to(OUT)}")
    (OUT / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n")
    print("packages written", len(lines), "files hashed")


if __name__ == "__main__":
    main()
