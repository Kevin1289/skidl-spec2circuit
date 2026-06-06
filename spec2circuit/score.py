"""Aggregate graded candidates into results.json.

Offline we grade every recorded candidate (correct + wrong). To populate a
leaderboard without live model runs we synthesize two illustrative pseudo-models:
``expert`` always picks the correct circuit; ``naive-llm`` picks the wrong one
where a documented trap exists — i.e. it falls into exactly the traps encoded here.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from .models import Candidate, Task, Verdict

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


def _netlist_code(task: Task, cand: Candidate) -> str | None:
    if not cand.netlist:
        return None
    p = task.dir / "candidates" / cand.netlist
    return p.read_text() if p.exists() else None


def _golden_summary(task: Task) -> str:
    g = task.golden
    if isinstance(g, dict) and g:
        return ", ".join(f"{k}={float(v):.4g}" for k, v in g.items() if isinstance(v, (int, float))) or "—"
    return "clean netlist required" if not task.solvable else "—"


def build_results(graded: list[tuple[Task, Candidate, Verdict]], mode: str) -> dict:
    by_task: dict[str, dict] = {}
    order: list[str] = []
    for task, cand, verdict in graded:
        if task.id not in by_task:
            order.append(task.id)
            assets = {}
            if (ASSETS / f"{task.id}.svg").exists():
                assets["schematic"] = f"assets/{task.id}.svg"
            if (ASSETS / f"{task.id}.plot.json").exists():
                assets["plot"] = f"assets/{task.id}.plot.json"
            by_task[task.id] = {
                "id": task.id, "title": task.title, "category": task.category,
                "difficulty": task.difficulty, "prompt": task.prompt, "spec": task.spec,
                "golden_summary": _golden_summary(task), "assets": assets, "candidates": [],
            }
        by_task[task.id]["candidates"].append({
            "name": cand.name, "label": cand.label, "failure_class": cand.failure_class,
            "description": cand.description, "passed": verdict.passed,
            "score": round(verdict.score, 4), "detail": verdict.detail,
            "netlist_code": _netlist_code(task, cand),
        })

    tasks = [by_task[t] for t in order]
    categories = sorted({t["category"] for t in tasks})

    def score_model(name: str) -> dict:
        if name == "expert":
            pick = lambda cs: next((c for c in cs if c["label"] == "correct"), cs[0] if cs else None)
        else:
            pick = lambda cs: next((c for c in cs if c["label"] == "wrong"),
                                   next((c for c in cs if c["label"] == "correct"), None))
        per_cat = defaultdict(list)
        for te in tasks:
            c = pick(te["candidates"])
            if c:
                per_cat[te["category"]].append(1 if c["passed"] else 0)
        total = sum(len(v) for v in per_cat.values())
        solved = sum(sum(v) for v in per_cat.values())
        return {"model": name, "overall": round(solved / total, 4) if total else None,
                "solved": solved, "total": total,
                "by_category": {k: round(sum(v) / len(v), 4) for k, v in per_cat.items()}}

    leaderboard = [score_model("expert"), score_model("naive-llm")]

    tax: Counter = Counter()
    example: dict[str, str] = {}
    for te in tasks:
        for c in te["candidates"]:
            if c["label"] == "wrong" and not c["passed"] and c["failure_class"]:
                tax[c["failure_class"]] += 1
                example.setdefault(c["failure_class"], te["id"])
    failure_taxonomy = [{"failure_class": k, "count": v, "example_task": example[k]}
                        for k, v in tax.most_common()]

    return {"suite": "skidl-spec2circuit", "mode": mode, "categories": categories,
            "tasks": tasks, "leaderboard": leaderboard, "failure_taxonomy": failure_taxonomy}


def write_results(results: dict, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2))
