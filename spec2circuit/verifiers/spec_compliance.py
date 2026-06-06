"""Grade a circuit's figures of merit against the golden spec, per-key tolerance.

This is the verifier behind most tasks: a wrong circuit (swapped R/C, swapped
Rf/Rg, a MOSFET with drain/source reversed) *simulates cleanly* but misses the
target — so "did it run" is useless; only a tolerance check against golden FOMs
catches it.
"""
from __future__ import annotations

from typing import Any

from ..models import Task, Verdict


def _within(got: float, exp: float, tol: dict) -> bool:
    diff = abs(got - exp)
    if "abs" in tol:
        return diff <= tol["abs"]
    rel = tol.get("rel", 0.05)
    return diff <= rel * abs(exp) if exp != 0 else diff <= rel


def verify(task: Task, produced: Any, params: dict) -> Verdict:
    golden = task.golden or {}
    if not isinstance(produced, dict):
        return Verdict(False, 0.0, "candidate produced no FOM dict", golden, produced)

    tolerances = params.get("tolerances", {})
    fails, oks = [], 0
    for key, exp in golden.items():
        if not isinstance(exp, (int, float)):
            continue
        if key not in produced:
            fails.append(f"{key}: missing")
            continue
        tol = tolerances.get(key, {"rel": 0.05})
        got = produced[key]
        if _within(float(got), float(exp), tol):
            oks += 1
        else:
            fails.append(f"{key}: got {got:.4g} vs {exp:.4g} (tol {tol})")

    total = oks + len(fails)
    if not fails:
        detail = "; ".join(f"{k}={float(v):.4g}" for k, v in golden.items() if isinstance(v, (int, float)))
        return Verdict(True, 1.0, f"meets spec ({detail})", golden, produced)
    return Verdict(False, oks / total if total else 0.0,
                   "spec miss — " + "; ".join(fails), golden, produced)
