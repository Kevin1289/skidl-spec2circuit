"""Regenerate committed artifacts from authored inputs, using ngspice.

For each task (authored as task.json + build.json + candidates/*.cir [+ a schemdraw
drawing]) this:
  1. simulates every candidate netlist (ngspice),
  2. extracts its figures of merit,
  3. writes golden/answer.json (the correct candidate's FOMs),
  4. writes candidates/manifest.json (each candidate's recorded `produced`),
  5. writes assets/<id>.plot.json (Bode curves) and assets/<id>.svg (schematic).

So every committed number is sim-derived and internally consistent — no hand-typed
golden values.
"""
from __future__ import annotations

import json
from pathlib import Path

from .. import measure
from ..loader import load_task, task_dirs

ROOT = Path(__file__).resolve().parent.parent.parent
ASSETS = ROOT / "assets"


def _simulate(task, netlist_text: str) -> tuple[dict, dict]:
    """Return (fom, curves) for a netlist; curves = mag/tran arrays as lists."""
    names = {s["name"] for s in task.verifier_specs}
    produced, curves = {}, {}
    if "spec_compliance" in names:
        try:
            data = measure.run_ngspice(netlist_text)
            produced.update(measure.extract(data, task.expected.get("extract", {})))
            for k, arr in data.items():
                curves[k] = {"x": arr[:, 0].tolist(), "y": arr[:, 1].tolist()}
        except Exception as exc:
            # A broken circuit whose sim aborts (e.g. dead output -> db of 0) is a
            # legitimate FAILURE, not a build error: record no FOMs so spec_compliance fails.
            produced["_sim_error"] = f"{type(exc).__name__}: {exc}"
    if "netlist_sanity" in names:
        produced["netlist"] = netlist_text
    return produced, curves


def _schematic_svg(task_id: str) -> str | None:
    try:
        from . import schematics
        return schematics.draw(task_id)
    except Exception as exc:  # schematic is best-effort; dashboard falls back to netlist text
        print(f"  (schematic skipped for {task_id}: {type(exc).__name__}: {exc})")
        return None


def build_task(task_dir: Path) -> None:
    task = load_task(task_dir)
    build = json.loads((task_dir / "build.json").read_text())
    correct_name = build["correct"]
    manifest_cands, plot_curves, golden = [], {}, {}

    for c in build["candidates"]:
        text = (task_dir / "candidates" / c["netlist"]).read_text()
        produced, curves = _simulate(task, text)
        manifest_cands.append({
            "name": c["name"], "label": c["label"], "netlist": c["netlist"],
            "failure_class": c.get("failure_class"), "description": c.get("description", ""),
            "produced": produced,
        })
        if c["name"] == correct_name:
            golden = {k: v for k, v in produced.items() if isinstance(v, (int, float))}
        if curves.get("mag"):
            plot_curves[c["name"]] = curves["mag"]

    (task_dir / "golden").mkdir(exist_ok=True)
    (task_dir / "golden" / "answer.json").write_text(json.dumps(golden, indent=2))
    (task_dir / "candidates" / "manifest.json").write_text(
        json.dumps({"candidates": manifest_cands}, indent=2))

    ASSETS.mkdir(exist_ok=True)
    if plot_curves:
        (ASSETS / f"{task.id}.plot.json").write_text(
            json.dumps({"axis": "freq_db", "curves": plot_curves, "golden": golden}))
    svg = _schematic_svg(task.id)
    if svg:
        (ASSETS / f"{task.id}.svg").write_text(svg)
    print(f"  built {task.id}: golden={golden or '(structural)'} "
          f"({len(manifest_cands)} candidates)")


def main() -> int:
    if not measure.ngspice_available():
        print("ngspice not found — run this inside the worker (`make build`).")
        return 1
    dirs = task_dirs()
    if not dirs:
        print("no tasks found.")
        return 1
    print(f"building {len(dirs)} task(s) with ngspice...")
    for d in dirs:
        build_task(d)
    print("done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
