"""Integration: re-simulate every candidate live in ngspice (requires ngspice).

Skipped by default (pyproject sets -m 'not integration'). Run in the worker:
    docker compose run --rm worker pytest -m integration
"""
from __future__ import annotations

import pytest

from spec2circuit import loader, runner

_LIVE = [(t, c) for t, cands in loader.load_all() for c in cands if c.netlist]


@pytest.mark.integration
@pytest.mark.parametrize("task,cand", _LIVE, ids=lambda x: getattr(x, "id", getattr(x, "name", "")))
def test_live_matches_label(task, cand):
    v = runner.run_live(task, cand)
    if cand.label == "correct":
        assert v.passed, f"{task.id}/{cand.name} should PASS live: {v.detail}"
    elif cand.label == "wrong":
        assert not v.passed, f"{task.id}/{cand.name} should FAIL live: {v.detail}"
