#!/usr/bin/env python3
"""Standalone HDA-1 verifier (stdlib + openssl; imports no CAIN code).

Usage: python3 -I verify_hda1_offline.py <dir containing HDA1_PREREGISTRATION.json,
       HDA1_PREREGISTRATION.tsr, HDA1_RAW_RESULTS.json, HDA1_RESULTS.json>
Checks: RFC 3161 timestamp over the preregistration; raw results bound to the
preregistration hash; seeds re-derived from the recorded drand randomness; every
(arm, seed) present exactly once; every reported mean, paired difference, CI,
ratio, pass flag and the verdict recomputed from raw rows.
"""
import hashlib, json, math, pathlib, statistics as st, subprocess, sys
D = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
fails = []
def chk(name, ok):
    print(("PASS " if ok else "FAIL ") + name); (None if ok else fails.append(name))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
pre_p = D / "HDA1_PREREGISTRATION.json"; pre = json.loads(pre_p.read_text())
raw = json.loads((D / "HDA1_RAW_RESULTS.json").read_text()); res = json.loads((D / "HDA1_RESULTS.json").read_text())
v = subprocess.run(["openssl", "ts", "-verify", "-data", str(pre_p), "-in", str(D / "HDA1_PREREGISTRATION.tsr"),
                    "-CAfile", "/etc/ssl/certs/ca-certificates.crt"], capture_output=True, text=True)
chk("rfc3161 timestamp verifies over preregistration", "Verification: OK" in v.stdout + v.stderr)
chk("raw results bound to preregistration hash", raw["prereg_sha256"] == sha(pre_p))
chk("results bound to preregistration hash", res["prereg_sha256"] == sha(pre_p))
def seeds_from(r, n, lo):
    out, i, b = [], 0, bytes.fromhex(r)
    while len(out) < n:
        s = int.from_bytes(hashlib.sha256(b + i.to_bytes(4, "big")).digest()[:4], "big") % 90000 + lo
        if s not in out: out.append(s)
        i += 1
    return out
for salt, lo in (("A", 300000), ("B", 400000)):
    sd = pre["salts"][salt]
    chk(f"salt {salt} seeds re-derived from drand randomness", seeds_from(sd["randomness"], len(sd["seeds"]), lo) == sd["seeds"])
TQ = {19: 2.093, 29: 2.045, 39: 2.023, 49: 2.010, 59: 2.001}
rule = pre["decision_rule"]; allpass = True
for salt, rows in raw["rows"].items():
    seeds = pre["salts"][salt]["seeds"]; by = {}
    for r in rows: by.setdefault(r["name"], {}).setdefault(r["seed"], []).append(r)
    chk(f"salt {salt}: every (arm, seed) exactly once",
        set(by) == set(pre["arms"]) and all(sorted(by[a]) == sorted(seeds) and all(len(x) == 1 for x in by[a].values()) for a in by))
    val = lambda a, k: [by[a][s][0][k] for s in seeds]
    R = res["salts"][salt]
    for a in pre["arms"]:
        chk(f"salt {salt} {a}: mean solve recomputed", abs(R["arms"][a]["solve"] - round(st.fmean(val(a, "final_all_solve_rate")), 6)) < 1e-9)
    p = pre["primary"]; d = [x - y for x, y in zip(val(p["treatment"], p["metric"]), val(p["control"], p["metric"]))]
    m = st.fmean(d); se = st.stdev(d) / math.sqrt(len(d)); q = TQ.get(len(d) - 1, 1.96)
    P = R["primary"]
    chk(f"salt {salt}: primary mean recomputed", abs(P["mean"] - round(m, 6)) < 1e-9)
    chk(f"salt {salt}: primary CI recomputed", abs(P["ci95"][0] - round(m - q * se, 6)) < 1e-9)
    ratio = st.fmean(val(p["treatment"], "full_ops")) / st.fmean(val(p["control"], "full_ops"))
    fp = sum(val(p["treatment"], "false_positives"))
    ok = m >= rule["sesoi"] and (m - q * se) > 0 and ratio <= rule["max_ops_ratio"] and fp == 0
    chk(f"salt {salt}: pass flag recomputed ({ok})", P["pass"] == ok); allpass &= ok
    print(f"  salt {salt}: diff={m:+.4f} ci_low={m - q*se:+.4f} full_ops_ratio={ratio:.3f} fp={fp}")
chk("verdict recomputed", res["verdict"] == (rule["pass_verdict"] if allpass else rule["fail_verdict"]))
print("OVERALL", "PASS" if not fails else f"FAIL ({len(fails)})"); sys.exit(1 if fails else 0)
