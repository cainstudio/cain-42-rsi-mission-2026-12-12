"""Attach the extra development controls to the compute-matched comparisons."""
from __future__ import annotations

import json
import pathlib

OUT = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12")


def main():
    main = json.loads((OUT / "CAIN_COMPUTE_MATCHED_COMPARISONS.json").read_text())
    extra = json.loads((OUT / "DEV_EXTRA_ARMS.json").read_text())
    main["development_controls"] = {
        "note": ("12 development seeds, not confirmatory. HUMAN_M4 uses a 4x nominal budget, so it is not "
                 "compute-matched; AI_FROZEN_STREAM is the HDA-1 AI procedure with the original capped stream; "
                 "V2_NO_DIAG sets the diagnostic prior to the CAIN-42 default strength."),
        "summary": extra["summary"],
        "comparison": {
            "HUMAN_M4_vs_HUMAN": round(extra["summary"]["HUMAN_M4"]["final_all_solve_rate"] - 0.825, 6),
            "AI_FROZEN_STREAM_vs_HUMAN": round(extra["summary"]["AI_FROZEN_STREAM"]["final_all_solve_rate"] - 0.825, 6),
            "V2_NO_DIAG_vs_V2_FULL": round(extra["summary"]["V2_NO_DIAG"]["final_all_solve_rate"] - 0.9639, 6),
        },
        "interpretation": ("Four-times budget does not help the human procedure (0.819 vs 0.825): it is stream-exhausted. "
                           "The AI procedure on the original capped stream collapses to the human level (0.822), confirming "
                           "that budget-filling is the active ingredient. Weaker diagnosis keeps V2's solve rate but costs "
                           "~24% more full ops, so the diagnostic prior is a compute-efficiency lever, not a capability lever."),
    }
    (OUT / "CAIN_COMPUTE_MATCHED_COMPARISONS.json").write_text(json.dumps(main, indent=1) + "\n")
    print("merged dev controls")


if __name__ == "__main__":
    main()
