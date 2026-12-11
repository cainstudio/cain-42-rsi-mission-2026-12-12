#!/usr/bin/env python3
"""Fail-closed verification of the CAIN-42 RSI preregistration.

Checks the RFC-3161 timestamp, every frozen file hash, and re-derives every
confirmatory seed from the recorded drand randomness.  Exits non-zero on any
mismatch, so a confirmatory run cannot start on altered code or seeds.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path("/root/cain-studio-platform")
OUT = REPO / "CAIN42_RSI_2026-12-12"
PRE = OUT / "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json"


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def seeds_from(randomness, n, lo, tag):
    b = bytes.fromhex(randomness)
    out, i = [], 0
    while len(out) < n:
        s = int.from_bytes(hashlib.sha256(tag.encode() + b + i.to_bytes(4, "big")).digest()[:4],
                           "big") % 90000 + lo
        if s not in out:
            out.append(s)
        i += 1
    return out


def main():
    pre = json.loads(PRE.read_text())
    fails = []

    def chk(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            fails.append(name)

    v = subprocess.run(["openssl", "ts", "-verify", "-data", str(PRE),
                        "-in", str(PRE.with_suffix(".tsr")),
                        "-CAfile", "/etc/ssl/certs/ca-certificates.crt"],
                       capture_output=True, text=True)
    chk("RFC-3161 timestamp verifies over preregistration",
        "Verification: OK" in v.stdout + v.stderr)
    for f, h in pre["hashed_files"].items():
        chk(f"frozen hash {f}", sha(REPO / f) == h)
    for salt, lo, tag in (("A", 600000, "v2"), ("B", 700000, "v2")):
        sd = pre["salts"][salt]
        chk(f"salt {salt} V2 seeds re-derived",
            seeds_from(sd["randomness"], 30, lo, tag) == sd["v2_seeds"])
    for salt, lo, tag in (("A", 650000, "rsi"), ("B", 750000, "rsi")):
        sd = pre["salts"][salt]
        chk(f"salt {salt} RSI seeds re-derived",
            seeds_from(sd["randomness"], 20, lo, tag) == sd["rsi_seeds"])
    print("PREREG", "VERIFIED" if not fails else f"FAILED ({len(fails)})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
