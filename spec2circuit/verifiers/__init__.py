"""Verifier registry."""
from __future__ import annotations

from typing import Any, Callable

from . import netlist_sanity, spec_compliance
from ..models import Task, Verdict

Verifier = Callable[[Task, Any, dict], Verdict]

REGISTRY: dict[str, Verifier] = {
    "spec_compliance": spec_compliance.verify,
    "netlist_sanity": netlist_sanity.verify,
}


def get_verifier(name: str) -> Verifier:
    try:
        return REGISTRY[name]
    except KeyError:
        raise KeyError(f"unknown verifier '{name}'. Known: {sorted(REGISTRY)}") from None
