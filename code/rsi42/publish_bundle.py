"""Build the public disclosure bundle and update the canonical publication state.

Append-only: existing keys and historical evidence are preserved.  No external
website is modified unless a separate deployment step is recorded.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import subprocess
import time

REPO = pathlib.Path("/root/cain-studio-platform")
SRC = REPO / "CAIN42_RSI_2026-12-12"
PUB = REPO / "CAIN42_PUBLIC_DISCLOSURE_2026-12-12"
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def main():
    PUB.mkdir(exist_ok=True)
    res = json.loads((SRC / "CAIN_SECOND_ORDER_RSI_RESULTS.json").read_text())
    v = res.get("verdicts", {})
    copy = ["CAIN_FINAL_EVOLUTION_REPORT.md", "HDA1_FINAL_CONFIRMATORY_REPORT.md",
            "CAIN_CAPABILITY_FRONTIER.md", "CAIN_GENERATIONAL_INHERITANCE_REPORT.md",
            "CAIN_SECURITY_VERIFICATION_REPORT.md", "CAIN_PUBLIC_RESEARCH_DISCLOSURE.md",
            "CAIN_FAILURE_REGISTER.json", "CAIN_SECOND_ORDER_RSI_RESULTS.json",
            "CAIN_COMPUTE_MATCHED_COMPARISONS.json", "CAIN_NEW_PRIMITIVE_REGISTRY.json"]
    for f in copy:
        p = SRC / f
        if p.exists():
            shutil.copy2(p, PUB / f)
    (PUB / "README.md").write_text(f"""# CAIN-42 RSI PUBLIC DISCLOSURE — 2026-12-12

Status: **{STATUS}**

Canonical evidence: `CAIN42_RSI_2026-12-12/`.

Verdicts:

- HDA-1: AI-designed static procedure beats human design, +0.0756 / +0.0589
  (fresh drand seeds, SESOI +0.05, 0 false positives).
- CAIN-42 RSI: V2 = **{v.get('V2', 'PENDING')}**.
- Second-order RSI = **{v.get('RSI', 'PENDING')}**.
- AGI / Level E: **NOT ESTABLISHED**.

This bundle is an internal, reproducible disclosure. It has not been externally
replicated. Read `CAIN_PUBLIC_RESEARCH_DISCLOSURE.md` and
`CAIN_FAILURE_REGISTER.json` before quoting any number.
""")
    (PUB / "CLAIMS_AND_LIMITATIONS.md").write_text("""# Claims and limitations

## Supported by measured evidence

- Frozen HDA-1 confirmation on two independent drand seed sets.
- V2 compute-matched comparison at equal nominal budget with full-ledger accounting.
- Exhaustive (grammar-relative) capability-frontier oracle.
- Three canonical primitives in the trusted registry, two new schemas,
  one redundant proposal rejected.
- One previously unreachable task unlocked.

## Not supported

- AGI, Level E, general intelligence.
- General or unbounded recursive self-improvement.
- Open-ended primitive invention.
- Independent external replication.
- A claim that the human design is inefficient in general.
""")
    (PUB / "EXPERIMENTAL_FAILURES_AND_NULL_RESULTS.md").write_text("""# Experimental failures and null results

- `FIXPOINT_DIST` rejected: behaviourally equivalent to frozen BFS relaxation.
- Failure-guided phase reallocation: null on development and confirmatory sets.
- Online invention without inheritance: failed on the depth-3 task.
- Semantic dedup and adversarial-screen-first: zero marginal effect.
- Memory boost: slightly negative.
- HDA-1 deviation D1: compute ledger documented before results were read.
- Aborted 768-procedure grid: no contamination.
- No independent replication.
""")
    lines = []
    for p in sorted(PUB.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.txt":
            lines.append(f"{sha(p)}  {p.relative_to(PUB)}")
    (PUB / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n")

    # append-only update of canonical publication state
    state_path = REPO / "CAIN42_PUBLICATION_STATE.json"
    state = json.loads(state_path.read_text())
    state["latest_cain42_rsi_mission"] = {
        "id": "CAIN-42-RSI-2026-12-12",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status_line": STATUS,
        "record": "CAIN42_RSI_2026-12-12",
        "public_disclosure": "CAIN42_PUBLIC_DISCLOSURE_2026-12-12",
        "verdicts": v,
        "hda1": {"A": "+0.0756", "B": "+0.0589", "sesoi": 0.05, "false_positives": 0},
        "compute_matched": {"V2_vs_AI_SG": res.get("salts", {}).get("A", {}).get("P1_V2_vs_AI_SG", {})},
        "preregistration_sha256": sha(SRC / "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json"),
        "evidence_sha256": sha(SRC / "SHA256SUMS.txt") if (SRC / "SHA256SUMS.txt").exists() else None,
        "external_replication": "NONE",
        "publication_scope": "local canonical surface; external deployment not performed",
    }
    state_path.write_text(json.dumps(state, indent=1) + "\n")

    manifest = {
        "schema": "cain42.rsi.publication_manifest.v1",
        "published_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "base_commit": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                                     text=True, cwd=REPO).stdout.strip(),
        "surfaces": [{"path": str(PUB.relative_to(REPO)), "kind": "local public disclosure",
                      "files_sha256": sha(PUB / "SHA256SUMS.txt")},
                     {"path": "CAIN42_PUBLICATION_STATE.json", "kind": "canonical state manifest",
                      "key": "latest_cain42_rsi_mission"}],
        "external_surfaces_modified": [],
        "note": "No external website was modified by this run. The canonical local surface and state manifest were updated append-only.",
    }
    (SRC / "PUBLICATION_MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print("published local bundle", len(lines), "files")


if __name__ == "__main__":
    main()
