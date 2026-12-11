"""Compute-matched experiment runner for CAIN-42 RSI Phase 5/7.

All arms run the same frozen engine, the same task draws, the same operation
caps and the same fail-closed gates.  The only differences are the discovery
procedure and (for the requested control) the nominal budget multiplier.

Full-ledger accounting charges EVERY evaluation, including fresh-task and
final-evaluation search, exactly as HDA-1's deviation D1 requires.
"""
from __future__ import annotations

import copy
import json
import pathlib
import random
import sys
from typing import Any

sys.path.insert(0, "/root/cain-studio-platform")

from cain.ksr81r import engine as E, meta as M
from cain.hda import mechanisms as HDA
from cain.rsi42 import ext_ir as X
from cain.rsi42 import cache as CACHE
from cain.rsi42 import inventor as INV
from cain.rsi42 import stream_v2 as V

X.install()
CACHE.install()
HDA.install()
V.install()

# ---- full compute ledger (wraps the installed attempt function) ----
_FULL = {"ops": 0}
_ATTEMPT = E.attempt_invention
_EXIST = E.try_solve_with_existing


def _inv(*a, **k):
    r = _ATTEMPT(*a, **k)
    _FULL["ops"] += r["total_ops"]
    return r


def _exist(*a, **k):
    m, ops = _EXIST(*a, **k)
    _FULL["ops"] += ops
    return m, ops


E.attempt_invention, E.try_solve_with_existing = _inv, _exist

HUMAN = dict(M.HUMAN_DESIGNED_PROC)
AI_BF = dict(HUMAN, stream_mode="budget_filled", two_cap=2000)
AI_SG = dict(AI_BF, virtual_stage1=True, virt_k=8)
V2 = dict(AI_SG, v2_mode=True, v2_phase_a=0.55, v2_phase_b=0.25,
          v2_phase_c=0.20, v2_failure_guided=True, v2_invent=True)

ARMS: dict[str, dict[str, Any]] = {
    "HUMAN":         {"proc": HUMAN, "mult": 6, "registry": False},
    "HUMAN_M4":      {"proc": HUMAN, "mult": 24, "registry": False},
    "AI_BF":         {"proc": AI_BF, "mult": 6, "registry": False},
    "AI_SG":         {"proc": AI_SG, "mult": 6, "registry": False},
    "AI_FROZEN_STREAM": {"proc": dict(AI_SG, stream_mode="standard"), "mult": 6, "registry": False},
    "V2_FULL":       {"proc": V2, "mult": 6, "registry": True},
    "V2_NO_INVENT":  {"proc": dict(V2, v2_invent=False), "mult": 6, "registry": False},
    "V2_NO_ADAPT":   {"proc": dict(V2, v2_failure_guided=False, v2_phase_a=0.75,
                                    v2_phase_c=0.25), "mult": 6, "registry": True},
    "V2_NO_DIAG":    {"proc": dict(V2, diag_prior_strength=0.25), "mult": 6, "registry": True},
    "V2_NO_REGISTRY": {"proc": V2, "mult": 6, "registry": False},
    "RANDOM":        {"proc": dict(V2, v2_random=True, v2_invent=False,
                                    v2_failure_guided=False, v2_phase_a=0.8,
                                    v2_phase_c=0.2), "mult": 6, "registry": False},
}

REG_PATH = pathlib.Path("/root/cain-studio-platform/CAIN42_RSI_2026-12-12/CAIN_NEW_PRIMITIVE_REGISTRY.json")


def load_registry() -> list[dict]:
    if not REG_PATH.exists():
        return []
    return json.loads(REG_PATH.read_text())["primitives"]


def run_one(arm: str, seed: int, gens: int = 10) -> dict:
    spec = ARMS[arm]
    return run_proc_static(arm, spec["proc"], seed, mult=spec["mult"],
                           gens=gens, use_registry=spec["registry"])


def run_proc_static(name: str, proc: dict, seed: int, mult: int = 6,
                    gens: int = 10, use_registry: bool = False) -> dict:
    proc = copy.deepcopy(proc)
    INV.load_registry(load_registry() if use_registry else [])
    M.HUMAN_DESIGNED_PROC.clear()
    M.HUMAN_DESIGNED_PROC.update(proc)
    _FULL["ops"] = 0
    r = E.run_arm_for_seed(seed, "HUMAN_DESIGNED_META", gens=gens,
                           base_budget=E.BASE_EVAL_BUDGET * mult)
    s = r["summary"]
    return {
        "arm": name, "seed": seed, "mult": mult, "proc": proc,
        "final_all_solve_rate": s["final_all_solve_rate"],
        "final_tier34_solve_rate": s["final_tier34_solve_rate"],
        "transfer_dynamic_rate": s["transfer_dynamic_rate"],
        "inventor_only_solve_rate": s["inventor_only_solve_rate"],
        "eval_ops_total": s["eval_ops_total"],
        "full_ops": _FULL["ops"],
        "inventions_admitted": s["inventions_admitted"],
        "false_positives": s["false_positives"],
        "library_size_final": s["library_size_final"],
        "early_fresh_solve": s["early_fresh_solve"],
        "late_fresh_solve": s["late_fresh_solve"],
        "compounding_delta": s["compounding_delta"],
        "meta_adoptions": s["meta_adoptions"],
        "wall_s": round(r["wall_s"], 3),
        "gen_rows": r["gen_rows"],
        "library": r["library"],
        "final_meta_proc": s["final_meta_proc"],
    }
