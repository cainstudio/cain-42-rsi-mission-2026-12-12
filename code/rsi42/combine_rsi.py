"""Combine the two RSI confirmatory salt files into one preregistered bundle."""
from __future__ import annotations

import json
import pathlib

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")


def main():
    a = json.loads((OUT / "RSI_CONFIRM_A.json").read_text())
    b = json.loads((OUT / "RSI_CONFIRM_B.json").read_text())
    payload = {
        "schema": "cain42.rsi.second_order.confirm.v1",
        "seeds_A": a["seeds"], "seeds_B": b["seeds"],
        "arms": a["arms"], "gens": a["gens"],
        "salts": {"A": {"rows": a["rows"], "summary": a["summary"]},
                  "B": {"rows": b["rows"], "summary": b["summary"]}},
    }
    (OUT / "RSI_CONFIRM_RESULTS.json").write_text(json.dumps(payload, indent=1) + "\n")
    print("combined RSI confirm")


if __name__ == "__main__":
    main()
