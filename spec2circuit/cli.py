"""`spec2circuit` CLI.

    spec2circuit validate            # schema-check every task
    spec2circuit build               # (re)generate golden FOMs + manifests + assets via ngspice
    spec2circuit run [--offline|--live] [--check]
    spec2circuit export
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import loader, runner, score
from .models import Candidate

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "results" / "results.json"


def cmd_validate(_a) -> int:
    from jsonschema import Draft202012Validator
    v = Draft202012Validator(loader.load_schema())
    dirs = loader.task_dirs()
    errors = []
    for d in dirs:
        data = json.loads((d / "task.json").read_text())
        errs = sorted(v.iter_errors(data), key=lambda e: list(e.path))
        if errs:
            errors.append((d.name, [e.message for e in errs]))
    print(f"validated {len(dirs) - len(errors)} task(s)")
    for n, msgs in errors:
        print(f"  ✗ {n}: {msgs}")
    return 1 if errors else 0


def cmd_build(_a) -> int:
    from .builder import generate
    return generate.main()


def cmd_run(args) -> int:
    mode = "live" if args.live else "offline"
    graded = []
    for task, cands in loader.load_all():
        for c in cands:
            verdict = runner.run_live(task, c) if args.live else runner.run_offline(task, c)
            graded.append((task, c, verdict))
    results = score.build_results(graded, mode)
    score.write_results(results, Path(args.out))
    _summary(results)
    print(f"\nwrote {args.out}")
    if args.check:
        return _invariants(graded)
    return 0


def cmd_export(args) -> int:
    from .export import write
    n, p = write(Path(args.out))
    print(f"wrote {n} records, {p} preference pairs -> {args.out}")
    return 0


def _summary(results: dict) -> None:
    print(f"\n{results['suite']} [{results['mode']}] {len(results['tasks'])} tasks, "
          f"categories: {', '.join(results['categories'])}\n\nLeaderboard:")
    for r in results["leaderboard"]:
        ov = "—" if r["overall"] is None else f"{r['overall'] * 100:.0f}%"
        print(f"  {r['model']:<12}{ov:>6}  ({r['solved']}/{r['total']})")
    if results["failure_taxonomy"]:
        print("\nFailure taxonomy:")
        for f in results["failure_taxonomy"]:
            print(f"  - {f['failure_class']} ×{f['count']} (e.g. {f['example_task']})")


def _invariants(graded) -> int:
    bad = []
    for task, c, v in graded:
        if c.label == "correct" and not v.passed:
            bad.append(f"CORRECT failed: {task.id}/{c.name} — {v.detail}")
        if c.label == "wrong" and v.passed:
            bad.append(f"WRONG passed: {task.id}/{c.name} — {v.detail}")
    if bad:
        print("\nINVARIANT VIOLATIONS:")
        for b in bad:
            print(f"  ✗ {b}")
        return 1
    print("\n✓ invariants hold: all correct pass, all wrong fail")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="spec2circuit", description="spec-to-circuit benchmark")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate").set_defaults(func=cmd_validate)
    sub.add_parser("build", help="regenerate golden/manifest/assets via ngspice").set_defaults(func=cmd_build)
    sp = sub.add_parser("run")
    g = sp.add_mutually_exclusive_group()
    g.add_argument("--offline", action="store_true")
    g.add_argument("--live", action="store_true")
    sp.add_argument("--out", default=str(DEFAULT_OUT))
    sp.add_argument("--check", action="store_true")
    sp.set_defaults(func=cmd_run)
    sp = sub.add_parser("export")
    sp.add_argument("--out", default=str(ROOT / "dataset"))
    sp.set_defaults(func=cmd_export)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
