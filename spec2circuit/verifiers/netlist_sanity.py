"""Static netlist check: catch dangling nets (a node referenced fewer than twice),
which AI-generated netlists do silently. Operates on the netlist text in
``produced["netlist"]`` (offline: recorded; live: the netlist the runner ran).
"""
from __future__ import annotations

from typing import Any

from ..models import Task, Verdict

_GROUND = {"0", "gnd", "gnd!"}
# element letter -> number of node terminals to read after the name
_NODES = {"R": 2, "C": 2, "L": 2, "V": 2, "I": 2, "D": 2, "Q": 3, "M": 4, "J": 3, "X": None}


def _node_counts(netlist: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for raw in netlist.splitlines():
        line = raw.strip()
        if not line or line[0] in "*.":
            continue
        toks = line.split()
        letter = line[0].upper()
        n = _NODES.get(letter, 2)
        if n is None:  # subcircuit call: nodes are tokens[1:-1]
            nodes = toks[1:-1]
        else:
            nodes = toks[1:1 + n]
        for nd in nodes:
            counts[nd] = counts.get(nd, 0) + 1
    return counts


def verify(task: Task, produced: Any, params: dict) -> Verdict:
    netlist = produced.get("netlist", "") if isinstance(produced, dict) else ""
    if not netlist:
        return Verdict(False, 0.0, "no netlist text to check", None, None)
    counts = _node_counts(netlist)
    dangling = sorted(n for n, c in counts.items() if n.lower() not in _GROUND and c < 2)
    if dangling:
        return Verdict(False, 0.0, f"dangling net(s): {dangling}", "no dangling nets", dangling)
    return Verdict(True, 1.0, "no dangling nets", "no dangling nets", [])
