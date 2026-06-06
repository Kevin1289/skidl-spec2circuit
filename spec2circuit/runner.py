"""Grade candidates — offline from recorded FOMs, or live by running ngspice."""
from __future__ import annotations

from typing import Any

from .models import Candidate, Task, Verdict
from .verifiers import get_verifier


def grade_produced(task: Task, produced: Any) -> Verdict:
    verdicts = []
    for spec in task.verifier_specs:
        fn = get_verifier(spec["name"])
        verdicts.append((spec["name"], fn(task, produced, spec.get("params", {}))))
    passed = all(v.passed for _, v in verdicts)
    score = sum(v.score for _, v in verdicts) / len(verdicts)
    detail = " ; ".join(f"[{n}] {v.detail}" for n, v in verdicts)
    return Verdict(passed, score, detail)


def run_offline(task: Task, candidate: Candidate) -> Verdict:
    if candidate.produced is None:
        return Verdict(False, 0.0, f"candidate '{candidate.name}' has no recorded output", None, None)
    return grade_produced(task, candidate.produced)


def run_live(task: Task, candidate: Candidate) -> Verdict:
    if not candidate.netlist:
        return run_offline(task, candidate)  # rejection/recorded-only candidates
    from . import measure

    sol = task.dir / "candidates" / candidate.netlist
    try:
        text = sol.read_text()
        names = {s["name"] for s in task.verifier_specs}
        produced: dict = {}
        if "spec_compliance" in names:
            produced.update(measure.simulate_and_extract(text, task.expected))
        if "netlist_sanity" in names:
            produced["netlist"] = text
    except Exception as exc:  # a failed sim is itself a failing result
        return Verdict(False, 0.0, f"live sim error: {type(exc).__name__}: {exc}", None, None)
    return grade_produced(task, produced)
