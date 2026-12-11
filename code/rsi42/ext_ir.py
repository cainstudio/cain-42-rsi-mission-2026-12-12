"""Extended micro-IR primitives for the CAIN-42 RSI mission.

Two genuinely new structural skeletons are added to the frozen KSR-81R micro-IR:

  DUAL_SCAN      two coupled sequential state registers (a, b) with a step update
                 for each.  This is strictly outside the single-accumulator
                 SEQ_SCAN space and enables running-extremum + derived-state
                 computations (drawdown, running range, condition-on-running-max
                 run lengths) in one pass.

  FIXPOINT_DIST  shortest-path / BFS distance relaxation over an unweighted graph
                 (init: 0 at src, 99 elsewhere; relax: min(self, nbr+1)).  The
                 frozen FIXPOINT_ITER only supports min/max/sum *neighbour*
                 aggregation without the +1 hop counter, so it cannot represent
                 distance at all.

Both kinds are pure JSON ASTs and are executed by a standalone interpreter.  The
frozen interpreter is patched only at runtime (``install()``); the source files
under cain/ksr81r stay byte-identical to the HDA-1 freeze.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from cain.ksr81r import domains as D
from cain.ksr81r import micro_ir as IR

# ---------------------------------------------------------------------------
# Extra expression atoms (reuse the frozen eval_ast vocabulary)
# ---------------------------------------------------------------------------

def E(op: str, *args: Any) -> dict:
    return {"op": op, "args": list(args)}


# DUAL_SCAN step templates.  step_a and step_b are evaluated against the same
# pre-step environment plus `na` (the just-computed new a) for step_b.
# (name, family, step_a, step_b, preferred emit)
DUAL_TEMPLATES: list[tuple[str, str, dict, dict, str]] = [
    # running max + running min -> span vector / final span
    ("range_span", "extrema",
     E("max", "a", "x"), E("min", "b", "x"), "span_vec"),
    ("range_span_last", "extrema",
     E("max", "a", "x"), E("min", "b", "x"), "last_span"),
    # running max + max drawdown
    ("drawdown", "extrema",
     E("max", "a", "x"), E("max", "b", E("sub", "na", "x")), "last_b"),
    # running max + current run length above half of running max
    ("above_half_rmax_run", "gated_run",
     E("max", "a", "x"),
     E("if_ge", "x", E("floordiv", "na", 2), E("add", "b", 1), 0), "max_b"),
    # running max + longest time since a new maximum (drawdown duration)
    ("dd_duration", "extrema",
     E("max", "a", "x"),
     E("if_gt", "x", "a", 0, E("add", "b", 1)), "max_b"),
    # running max + count of new maxima
    ("new_max_count", "gated_run",
     E("max", "a", "x"), E("if_gt", "x", "a", E("add", "b", 1), "b"), "last_b"),
    # running max + sum of drawdowns
    ("dd_sum", "extrema",
     E("max", "a", "x"), E("add", "b", E("sub", "na", "x")), "last_b"),
    # running max + max distance below running max (same as drawdown; kept as variant)
    ("above_half_rmax_run_const", "gated_run",
     E("max", "a", "x"),
     E("if_ge", "x", E("floordiv", "na", 2), E("add", "b", 1), 0), "max_b"),
    # running max + run length of x >= rmax - p
    ("within_p_of_max_run", "gated_run",
     E("max", "a", "x"),
     E("if_ge", "x", E("sub", "na", "p"), E("add", "b", 1), 0), "max_b"),
    # hysteresis state b (0/1) + count of transitions in a
    ("hysteresis_transitions", "latch",
     E("if_ge", "x", "p", 1, E("if_ge", E("neg", "p"), "x", 0, "a")),
     E("if_neq", "na", "b", E("add", "b", 1), "b"), "last_b"),
    # latch state + current run length in that state
    ("latch_run", "latch",
     E("if_ge", "x", "p", 1, E("if_ge", E("neg", "p"), "x", 0, "a")),
     E("if_neq", "na", "prev_a", E("add", "b", 1), 1), "max_b"),
    # running max + index of last new maximum
    ("last_max_index", "extrema",
     E("max", "a", "x"), E("if_gt", "x", "a", "idx", "b"), "last_b"),
]

DUAL_INITS = {
    "a": ("const_0", "first_x", "neg_inf", "const_1"),
    "b": ("const_0", "first_x", "const_1"),
}

DUAL_EMITS = ("vec_a", "vec_b", "span_vec", "last_span", "last_a", "last_b",
              "max_a", "max_b", "min_b", "sum_b", "count_pos_b")

# Hypothesis-first orderings used by the inventor/V2.  These orderings are
# derived from observable output shape only, never from task identity.
DUAL_TEMPLATE_PRIORITY_INT = (
    "drawdown", "above_half_rmax_run", "dd_duration", "within_p_of_max_run",
    "range_span_last", "new_max_count", "last_max_index", "dd_sum",
    "hysteresis_transitions", "latch_run", "above_half_rmax_run_const",
)
DUAL_TEMPLATE_PRIORITY_LIST = (
    "range_span", "range_span_last", "above_half_rmax_run", "latch_run",
    "new_max_count", "dd_duration", "drawdown", "within_p_of_max_run",
    "hysteresis_transitions", "dd_sum", "last_max_index",
    "above_half_rmax_run_const",
)
DUAL_EMIT_PRIORITY_INT = ("last_b", "max_b", "last_a", "max_a", "last_span",
                          "min_b", "sum_b", "count_pos_b")
DUAL_EMIT_PRIORITY_LIST = ("vec_a", "vec_b", "span_vec")
DUAL_INIT_A_PRIORITY = ("first_x", "neg_inf", "const_0", "const_1")
DUAL_INIT_B_PRIORITY = ("const_0", "first_x", "const_1")


def _init_value(mode: str, seq: list[int]) -> int:
    if mode == "const_0":
        return 0
    if mode == "const_1":
        return 1
    if mode == "first_x":
        return seq[0] if seq else 0
    if mode == "neg_inf":
        return -10 ** 9
    return 0


def _extract_seq(inp: Any) -> tuple[list[int], int]:
    return IR._extract_seq_and_param(inp)


def run_dual_scan(prog: dict, inp: Any) -> Any:
    seq, p = _extract_seq(inp)
    if not seq:
        return [] if prog["emit"] in ("vec_a", "vec_b", "span_vec") else 0
    a = _init_value(prog["init_a"], seq)
    b = _init_value(prog["init_b"], seq)
    out_a: list[int] = []
    out_b: list[int] = []
    out_s: list[int] = []
    prev_a = a
    prev_x = seq[0]
    for i, x in enumerate(seq):
        env = {"a": a, "b": b, "prev_a": prev_a, "x": x, "prev_x": prev_x,
               "idx": i, "p": p}
        na = IR.eval_ast(prog["step_a"], env)
        env2 = dict(env)
        env2["na"] = na
        nb = IR.eval_ast(prog["step_b"], env2)
        if na > 10 ** 12 or na < -10 ** 12 or nb > 10 ** 12 or nb < -10 ** 12:
            raise OverflowError("dual-scan integer overflow")
        prev_a, a, b = a, na, nb
        out_a.append(a)
        out_b.append(b)
        out_s.append(a - b)
        prev_x = x
    em = prog["emit"]
    if em == "vec_a":
        return out_a
    if em == "vec_b":
        return out_b
    if em == "span_vec":
        return out_s
    if em == "last_span":
        return out_s[-1]
    if em == "last_a":
        return out_a[-1]
    if em == "last_b":
        return out_b[-1]
    if em == "max_a":
        return max(out_a)
    if em == "max_b":
        return max(out_b)
    if em == "min_b":
        return min(out_b)
    if em == "sum_b":
        return sum(out_b)
    if em == "count_pos_b":
        return sum(1 for v in out_b if v > 0)
    raise ValueError(em)


def run_fixpoint_dist(prog: dict, inp: Any) -> Any:
    if len(inp) != 3:
        raise TypeError("FIXPOINT_DIST requires graph input (adj, vals, src)")
    adj, vals, src = inp
    n = len(adj)
    d = [0 if i == src else 99 for i in range(n)]
    for _ in range(n):
        changed = False
        nd = list(d)
        for u in range(n):
            best = d[u]
            for v in adj[u]:
                cand = d[v] + 1
                if cand < best:
                    best = cand
            if best != nd[u]:
                nd[u] = best
                changed = True
        d = nd
        if not changed:
            break
    em = prog["emit"]
    fin = [v for v in d if v < 99]
    if em == "vec":
        return d
    if em == "max_finite":
        return max(fin) if fin else 0
    if em == "min_vec":
        return min(d) if d else 0
    if em == "sum_finite":
        return sum(fin)
    if em == "count_finite":
        return len(fin)
    if em == "weighted_vals":
        return sum(v * w for v, w in zip(d, vals) if v < 99)
    if em == "far_ge3_max_vals":
        far = [v for di, v in zip(d, vals) if 3 <= di < 99]
        return max(far) if far else -999
    raise ValueError(em)


def run_generic_pipe(prog: dict, inp: Any, lib_map: dict | None = None) -> Any:
    """Second-stage program may be ANY single-stage program.

    This is a composition-skeleton invention, not a new arithmetic primitive.
    The frozen TWO_STAGE_COMP only permits a SEQ_SCAN as stage 2, which caps
    useful composition depth at two whenever a third stage is needed.
    """
    z = IR.run_micro_program(prog["stage1"], inp, lib_map)
    if not isinstance(z, list):
        raise TypeError("GENERIC_PIPE stage1 must output list")
    mode = prog.get("pipe", "direct")
    if mode == "direct":
        mid: Any = (z, 0)
    else:
        seq, p = _extract_seq(inp)
        if len(seq) != len(z):
            raise TypeError("GENERIC_PIPE length mismatch")
        if mode == "x_minus_z":
            mid = ([a - b for a, b in zip(seq, z)], p)
        elif mode == "z_minus_x":
            mid = ([b - a for a, b in zip(seq, z)], p)
        elif mode == "abs_x_minus_z":
            mid = ([abs(a - b) for a, b in zip(seq, z)], p)
        else:
            raise ValueError(mode)
    return IR.run_micro_program(prog["stage2"], mid, lib_map)


_ORIG_RUN = IR.run_micro_program


def run_micro_program(prog: dict, inp: Any, lib_map: dict | None = None) -> Any:
    kind = prog.get("kind")
    if kind == "DUAL_SCAN":
        return run_dual_scan(prog, inp)
    if kind == "FIXPOINT_DIST":
        return run_fixpoint_dist(prog, inp)
    if kind == "GENERIC_PIPE":
        return run_generic_pipe(prog, inp, lib_map)
    return _ORIG_RUN(prog, inp, lib_map)


_INSTALLED = False


def install() -> None:
    global _INSTALLED
    if _INSTALLED:
        return
    IR.run_micro_program = run_micro_program
    _INSTALLED = True


def program_hash(prog: dict) -> str:
    blob = json.dumps(prog, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()[:16]


# ---------------------------------------------------------------------------
# Enumeration of the extended single-stage space
# ---------------------------------------------------------------------------

def enumerate_dual_space(domain: str, out_type: str | None = None,
                         ordered: bool = False) -> list[dict]:
    if domain == "graph":
        return []
    if ordered:
        emits = (DUAL_EMIT_PRIORITY_LIST if out_type == "list"
                 else DUAL_EMIT_PRIORITY_INT)
        tnames = (DUAL_TEMPLATE_PRIORITY_LIST if out_type == "list"
                  else DUAL_TEMPLATE_PRIORITY_INT)
        by_name = {t[0]: t for t in DUAL_TEMPLATES}
        templates = [by_name[n] for n in tnames if n in by_name]
        init_a, init_b = DUAL_INIT_A_PRIORITY, DUAL_INIT_B_PRIORITY
    else:
        emits = ("vec_a", "vec_b", "span_vec") if out_type == "list" else ("last_span", "last_a", "last_b", "max_a", "max_b", "min_b", "sum_b", "count_pos_b")
        templates = DUAL_TEMPLATES
        init_a, init_b = DUAL_INITS["a"], DUAL_INITS["b"]
    out: list[dict] = []
    for name, family, sa, sb, _pref in templates:
        for ia in init_a:
            for ib in init_b:
                for em in emits:
                    out.append({
                        "kind": "DUAL_SCAN", "init_a": ia, "init_b": ib,
                        "step_a": sa, "step_b": sb, "emit": em,
                        "family_tag": family, "step_tag": name,
                    })
    return out


def enumerate_dist_space(out_type: str) -> list[dict]:
    emits = ("vec",) if out_type == "list" else ("max_finite", "sum_finite", "count_finite", "weighted_vals", "far_ge3_max_vals", "min_vec")
    return [{"kind": "FIXPOINT_DIST", "emit": em, "family_tag": "distance", "step_tag": "bfs"} for em in emits]


def extended_single_space(domain: str, out_type: str) -> list[dict]:
    """Frozen space plus the two invented skeletons."""
    base = IR.enumerate_single_stage_space(domain, out_type)
    ext = enumerate_dual_space(domain, out_type) + enumerate_dist_space(out_type)
    return base + ext
