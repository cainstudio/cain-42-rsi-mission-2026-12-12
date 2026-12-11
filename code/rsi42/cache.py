"""Runtime caches for candidate enumeration.

The frozen engine rebuilds the full single-stage and virtual two-stage space on
every invention attempt (200k+ dicts).  That is pure repeated computation, not
science.  These wrappers memoise the *enumeration* while preserving the exact
candidate set and the per-call random shuffle/slice semantics.  Source files
under cain/ksr81r are unchanged.

Correctness note: cached programs are never mutated by callers (all callers
sort/shuffle copies of the outer list), so sharing the inner dicts is safe.
"""
from __future__ import annotations

import copy
import random

from cain.ksr81r import micro_ir as IR

_ORIG_SINGLE = IR.enumerate_single_stage_space
_ORIG_TWO = IR.enumerate_two_stage_space

_SINGLE: dict[tuple, tuple] = {}
_TWO: dict[tuple, tuple] = {}


def cached_single(domain: str, out_type: str | None = None) -> list[dict]:
    key = (domain, out_type)
    if key not in _SINGLE:
        _SINGLE[key] = tuple(_ORIG_SINGLE(domain, out_type))
    return list(_SINGLE[key])


def cached_two(domain: str, out_type: str, library: list[dict],
               rng: random.Random, cap: int = 360) -> list[dict]:
    libkey = tuple(sorted(
        IR.program_hash(e["program"]) for e in library
        if e.get("domain") == domain and e.get("out_type") == "list"))
    key = (domain, out_type, libkey)
    if key not in _TWO:
        # Build once with a fixed rng and no cap; per-call shuffle/slice below.
        _TWO[key] = tuple(_ORIG_TWO(domain, out_type, library,
                                    random.Random(0), cap=10 ** 9))
    progs = list(_TWO[key])
    rng.shuffle(progs)
    return progs[:cap]


_INSTALLED = False


def install() -> None:
    global _INSTALLED
    if _INSTALLED:
        return
    IR.enumerate_single_stage_space = cached_single
    IR.enumerate_two_stage_space = cached_two
    _INSTALLED = True
