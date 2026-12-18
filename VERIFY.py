#!/usr/bin/env python3
"""Portable offline verifier for this repository (added 18 Dec 2026).

    python3 -I VERIFY.py          # from the repository root; no network needed

Why this file exists: the original verifiers
  CAIN42_RSI_2026-12-12/CAIN_REPRODUCTION_PACKAGE/verify_all.py   (hash-locked in SHA256SUMS.txt)
  code/rsi42/verify_prereg.py
hard-code REPO = /root/cain-studio-platform, a folder that exists only on CAIN's own
server, and expect the engine under cain/ (here it is under code/). On any other
machine they crash. They are left byte-for-byte unchanged. This script runs their
ORIGINAL logic: it checks each script's hash, copies it to a temporary folder,
replaces only that one path constant, and points it at a temporary root in which
cain/ is a link to this repository's code/ and CAIN42_RSI_2026-12-12/ is a link to
the real folder. Nothing is reimplemented.

Checks:
  1. verify_all.py itself matches its line in CAIN42_RSI_2026-12-12/SHA256SUMS.txt
  2. verify_all.py (original logic): 17 frozen file hashes, verdict fields, n = 30
  3. verify_prereg.py (original logic): RFC-3161 timestamp (needs `openssl`, offline,
     system CA bundle), 17 frozen hashes, all drand-derived seeds re-derived
  4. code/hda/verify_hda1_offline.py artifacts_hda (HDA-1 frozen record)
  5. artifacts_hda/ (17 files) against the list ARTIFACTS_HDA below. The HDA-1 record
     had no hash list; this one was made on 18 Dec 2026 from commit efe1ba8. The files are
     as first published in ad6bbeb, except artifacts_hda/HDA1_REPORT.md, reworded in
     237233e (16 Dec, one line, wording only). It detects later changes; it is not
     an original seal.
  6. both SHA256SUMS.txt files. Two files in CAIN42_RSI_2026-12-12 differ from that
     list for recorded reasons and are pinned to their exact current hashes below;
     any other difference, or any other content for these two, fails:
       PUBLICATION_MANIFEST.json: edited after the list in commit a923b9a (adds the
         list of published surfaces); the listed version is the one at commit
         ad6bbeb and can be checked with `git show ad6bbeb:<path> | sha256sum`.
       EVIDENCE_COMMIT.json: says itself it is "a post-commit addendum"; no public
         version ever matched the list. It holds commit ids, not results.

Not covered: code/ksr81r/verify_ksr81r_offline.py verifies the KSR-81R bundle, which
is not in this repository (see cainstudio/cain42-ksr81r-evidence and
cainstudio/cain-43-independent-reproduction). Run it there.
Exit code 0 only if every check above passes.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PKG = "CAIN42_RSI_2026-12-12"
OLD = 'REPO = pathlib.Path("/root/cain-studio-platform")'
KNOWN_EXCEPTIONS = {
    # file in PKG: (exact current sha256, reason)
    "PUBLICATION_MANIFEST.json": (
        "58e9385914075457111e76b5667aed08fa80f73a9845c39e873417122c2b3ded",
        "edited after SHA256SUMS in a923b9a; listed version = git ad6bbeb"),
    "EVIDENCE_COMMIT.json": (
        "4d7d5cb036f16a63dc6de629b8b0ed20d64e326c3e868bebb4b46878dbb8416d",
        "self-declared post-commit addendum; never matched the list"),
}
ARTIFACTS_HDA = {
    "artifacts_hda/dev/ablate_agg.json": "e4c3ae1617e873393943e2982b457c9a8c65148abddf779069a506e874c672b9",
    "artifacts_hda/dev/ablate_rows.json": "2aa6c333e6f080bdb96917457de9bd88b7cacba0ae6cc5e531783196f2dd107e",
    "artifacts_hda/dev/check24.log": "755f83133ce53dd739afaee430c80cdd5dd2d781eff5798537699bcdcda929fa",
    "artifacts_hda/dev/grid.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "artifacts_hda/dev/mech_check24.json": "4ac0dd7cb33b3db22fd89c589172c6dca56f6bc7b5861764634c53822e96845f",
    "artifacts_hda/dev/mech_mech1.json": "d8a73cd27f65c27c99c0628725942fe7bcef8e20dd3cffe11da39926f369c939",
    "artifacts_hda/dev/mult.log": "722e5e9683dd5fbc5a53e862eccac9e4fd5c044f55a05a89244976d9f355e70d",
    "artifacts_hda/HDA1_DESIGN.json": "c4b4bd2c7423418b0509a8007afd7453cfc452f2d2a9b6cd521e83e82ca78b0d",
    "artifacts_hda/HDA1_DEVIATIONS.json": "5a4d5a1626fe253c813ea2754a940b4ea2be35e43afddfd4ba401992733b64e5",
    "artifacts_hda/HDA1_PREREGISTRATION.json": "9bb37913dc7330d7c60b8108318cf4308dbf97a66d157bf35478a292a4cf06d6",
    "artifacts_hda/HDA1_PREREGISTRATION.tsq": "6d15afe6ba6672dad2a5d59a7786537b5fe6be4eb8b1ae14bc9aa4d744e93aca",
    "artifacts_hda/HDA1_PREREGISTRATION.tsr": "3d773e5908029797fd95d652392882b2db227513269ef244bb7594a294695516",
    "artifacts_hda/HDA1_RAW_RESULTS.json": "7bd0b6cdf97881a30f18e51b42eca4945b1d4b403c0766c57e8e6e78c8a69018",
    "artifacts_hda/HDA1_REPORT.md": "4df902aa597daba2b57692860a770aa7cae2091f9e11c0a07a6ac7b8d3a8f512",
    "artifacts_hda/HDA1_RESULTS.json": "71d00f6cef248a0e7ec96e51da8bf1fd2d15a3ceeb240b7047631ddc972f0e55",
    "artifacts_hda/HDA1_RUN.log": "83bd5b6189ab679d61eff219c640996d4101816a25092d99acccc69b181994ed",
    "artifacts_hda/HDA1_TSA.txt": "e4d2b76f9285c936675cecbe0709071914079e037269b1111691a8fdbfeb4fac",
}
results: list[tuple[str, bool, str]] = []


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f": {detail}" if detail else ""), flush=True)


def run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=600, env=env)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, str(e)
    return p.returncode, (p.stdout + p.stderr).strip()


def run_original(script: Path, vroot: Path, tmp: Path) -> tuple[int, str]:
    src = script.read_text()
    if src.count(OLD) != 1:
        return 2, f"expected exactly one '{OLD}' in {script.name}; script changed?"
    patched = tmp / f"portable_{script.name}"
    patched.write_text(src.replace(OLD, f"REPO = pathlib.Path({str(vroot)!r})"))
    return run([sys.executable, "-I", str(patched)], tmp)


def sums(listfile: Path, exceptions: dict) -> tuple[bool, str]:
    base = listfile.parent
    bad, excused, n = [], [], 0
    for line in listfile.read_text().splitlines():
        if not line.strip():
            continue
        want, rel = line.split(None, 1)
        rel = rel.lstrip("*").strip()
        n += 1
        p = base / rel
        got = sha(p) if p.is_file() else "missing"
        if got == want:
            continue
        if rel in exceptions and got == exceptions[rel][0]:
            excused.append(f"{rel} ({exceptions[rel][1]})")
        else:
            bad.append(f"{rel} ({'missing' if got == 'missing' else 'hash differs'})")
    return not bad and n > 0, f"{n} listed, bad={bad}, documented exceptions={excused}"


def main() -> int:
    print("PORTABLE VERIFIER — cain-42-rsi-mission-2026-12-12 (integrity + recorded statistics; not a re-run)")
    va = ROOT / PKG / "CAIN_REPRODUCTION_PACKAGE/verify_all.py"
    vp = ROOT / "code/rsi42/verify_prereg.py"
    listed = {l.split(None, 1)[1].strip(): l.split()[0]
              for l in (ROOT / PKG / "SHA256SUMS.txt").read_text().splitlines() if l.strip()}
    check("verify_all.py matches its SHA256SUMS line",
          sha(va) == listed.get("CAIN_REPRODUCTION_PACKAGE/verify_all.py"))
    with tempfile.TemporaryDirectory(prefix="rsi-mission-verify-") as td:
        tmp = Path(td)
        vroot = tmp / "root"
        vroot.mkdir()
        (vroot / "cain").symlink_to(ROOT / "code", target_is_directory=True)
        (vroot / PKG).symlink_to(ROOT / PKG, target_is_directory=True)
        rc, out = run_original(va, vroot, tmp)
        last = out.splitlines()[-1] if out else ""
        check("verify_all.py (original logic)", rc == 0 and last == "OVERALL PASS",
              f"rc={rc}; {out.count('PASS ')} PASS lines; {last}")
        if shutil.which("openssl") is None:
            check("verify_prereg.py (original logic)", False, "openssl not found (needed for the RFC-3161 check)")
        else:
            rc, out = run_original(vp, vroot, tmp)
            last = out.splitlines()[-1] if out else ""
            check("verify_prereg.py (original logic)", rc == 0 and last == "PREREG VERIFIED",
                  f"rc={rc}; {out.count('PASS ')} PASS lines; {last}")
    rc, out = run([sys.executable, "-I", "code/hda/verify_hda1_offline.py", "artifacts_hda"], ROOT)
    check("HDA-1 frozen record (code/hda/verify_hda1_offline.py artifacts_hda)",
          rc == 0 and out.splitlines()[-1:] == ["OVERALL PASS"], f"rc={rc}")
    bad = [f for f, h in ARTIFACTS_HDA.items() if not (ROOT / f).is_file() or sha(ROOT / f) != h]
    extra = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "artifacts_hda").rglob("*")
                   if p.is_file() and p.relative_to(ROOT).as_posix() not in ARTIFACTS_HDA)
    check("artifacts_hda/ matches its 18 Dec list", not bad and not extra and len(ARTIFACTS_HDA) == 17,
          f"{len(ARTIFACTS_HDA)} listed, bad={bad}, unlisted={extra}")
    ok, det = sums(ROOT / PKG / "SHA256SUMS.txt", KNOWN_EXCEPTIONS)
    check(f"{PKG}/SHA256SUMS.txt", ok, det)
    ok, det = sums(ROOT / "CAIN42_PUBLIC_DISCLOSURE_2026-12-12/SHA256SUMS.txt", {})
    check("CAIN42_PUBLIC_DISCLOSURE_2026-12-12/SHA256SUMS.txt", ok, det)
    n_ok = sum(r[1] for r in results)
    print(f"OVERALL: {'PASS' if n_ok == len(results) else 'FAIL'} ({n_ok}/{len(results)})")
    print("AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · internal study; "
          "INDEPENDENT SCIENTIFIC REPLICATION OF RSI: NOT OBTAINED")
    return 0 if n_ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
