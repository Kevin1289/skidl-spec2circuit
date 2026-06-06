"""Run ngspice on a SPICE netlist and extract figures of merit (FOMs).

Convention: each task's netlist contains a ``.control`` block that runs the
analysis and writes one vector per file via ``wrdata`` (two columns: sweep, value):

    mag.txt   -> freq, vdb(out)
    phase.txt -> freq, vp(out)
    tran.txt  -> time, v(out)

FOM extraction is done here in NumPy (robust, flexible) rather than via ngspice
`meas` quirks. ``task.expected.extract`` declares what to pull out, e.g.::

    {"dc_gain_db": {"type": "value_at", "file": "mag", "x": 10},
     "fc_hz":      {"type": "cutoff_3db", "file": "mag", "side": "high"}}
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

_FILES = {"mag": "mag.txt", "phase": "phase.txt", "tran": "tran.txt"}


def ngspice_available() -> bool:
    return shutil.which("ngspice") is not None


def run_ngspice(netlist_text: str) -> dict[str, np.ndarray]:
    """Run a netlist in a temp dir; return {logical_name: Nx2 array}."""
    with tempfile.TemporaryDirectory() as d:
        dp = Path(d)
        (dp / "circuit.cir").write_text(netlist_text)
        proc = subprocess.run(["ngspice", "-b", "circuit.cir"], cwd=d,
                              capture_output=True, text=True)
        out: dict[str, np.ndarray] = {}
        for name, fn in _FILES.items():
            f = dp / fn
            if f.exists() and f.stat().st_size > 0:
                out[name] = np.atleast_2d(np.loadtxt(f))
        if not out:
            raise RuntimeError(f"ngspice produced no data files.\nstderr:\n{proc.stderr[-800:]}")
        return out


def _curve(data: dict, file: str) -> tuple[np.ndarray, np.ndarray]:
    arr = data[file]
    return arr[:, 0], arr[:, 1]


def _cutoff_3db(x: np.ndarray, y: np.ndarray, side: str) -> float:
    """Frequency where y drops 3 dB from the passband peak, on the given side."""
    peak = float(np.max(y))
    target = peak - 3.0
    peak_i = int(np.argmax(y))
    if side == "high":
        seg = range(peak_i, len(y) - 1)
        cmp = lambda a, b: a >= target >= b
    else:  # low side (high-pass)
        seg = range(peak_i, 0, -1)
        cmp = lambda a, b: a >= target >= b
    for i in seg:
        j = i + 1 if side == "high" else i - 1
        a, b = y[i], y[j]
        if cmp(a, b) or (b >= target >= a):
            # linear interp on the crossing
            if a == b:
                return float(x[i])
            t = (target - a) / (b - a)
            return float(x[i] + t * (x[j] - x[i]))
    return float(x[-1] if side == "high" else x[0])


def extract(data: dict[str, np.ndarray], extract_spec: dict) -> dict[str, float]:
    fom: dict[str, float] = {}
    for key, cfg in extract_spec.items():
        x, y = _curve(data, cfg["file"])
        t = cfg["type"]
        if t == "value_at":
            fom[key] = float(y[int(np.argmin(np.abs(x - cfg["x"])))])
        elif t == "cutoff_3db":
            fom[key] = _cutoff_3db(x, y, cfg.get("side", "high"))
        elif t == "peak":
            fom[key] = float(np.max(y))
        elif t == "argmax":
            fom[key] = float(x[int(np.argmax(y))])
        elif t == "final":
            fom[key] = float(y[-1])
        else:
            raise ValueError(f"unknown extract type '{t}'")
    return fom


def simulate_and_extract(netlist_text: str, expected: dict) -> dict[str, float]:
    data = run_ngspice(netlist_text)
    return extract(data, expected.get("extract", {}))
