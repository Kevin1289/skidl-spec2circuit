"""Unit tests for the verifiers + the offline invariant over the real task library."""
from __future__ import annotations

import pytest

from spec2circuit import loader, runner
from spec2circuit.models import Task
from spec2circuit.verifiers import netlist_sanity, spec_compliance


def _task(**kw) -> Task:
    base = dict(id="t", title="t", category="filter", difficulty="easy", prompt="p",
                solvable=True, verifier={"name": "spec_compliance"})
    base.update(kw)
    return Task(**base)


def test_spec_compliance_tolerance():
    t = _task(golden={"fc_hz": 1000.0, "dc_gain_db": 0.0})
    ok = spec_compliance.verify(t, {"fc_hz": 1050.0, "dc_gain_db": 0.2},
                                {"tolerances": {"fc_hz": {"rel": 0.1}, "dc_gain_db": {"abs": 0.5}}})
    assert ok.passed
    bad = spec_compliance.verify(t, {"fc_hz": 320.0, "dc_gain_db": -25.0},
                                 {"tolerances": {"fc_hz": {"rel": 0.1}, "dc_gain_db": {"abs": 0.5}}})
    assert not bad.passed


def test_netlist_sanity_detects_dangling():
    t = _task(category="passive", verifier={"name": "netlist_sanity"})
    clean = "V1 in 0 DC 1\nR1 in out 1k\nR2 out 0 1k\n.end\n"
    dirty = clean.replace(".end", "R3 out n3 1k\n.end")
    assert netlist_sanity.verify(t, {"netlist": clean}, {}).passed
    assert not netlist_sanity.verify(t, {"netlist": dirty}, {}).passed


@pytest.mark.parametrize("task,cand",
                         [(t, c) for t, cands in loader.load_all() for c in cands],
                         ids=lambda x: getattr(x, "id", getattr(x, "name", "")))
def test_offline_invariant(task, cand):
    v = runner.run_offline(task, cand)
    if cand.label == "correct":
        assert v.passed, f"{task.id}/{cand.name} should PASS: {v.detail}"
    elif cand.label == "wrong":
        assert not v.passed, f"{task.id}/{cand.name} should FAIL: {v.detail}"
