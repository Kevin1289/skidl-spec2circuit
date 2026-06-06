"""Export the benchmark as AI-training data (records + preference pairs)."""
from __future__ import annotations

import json
from pathlib import Path

from . import loader, runner

ROOT = Path(__file__).resolve().parent.parent


def _netlist(task, cand) -> str | None:
    if not cand.netlist:
        return None
    p = task.dir / "candidates" / cand.netlist
    return p.read_text() if p.exists() else None


def build() -> tuple[list[dict], list[dict]]:
    records, pairs = [], []
    for task, cands in loader.load_all():
        for c in cands:
            v = runner.run_offline(task, c)
            records.append({
                "task_id": task.id, "category": task.category, "difficulty": task.difficulty,
                "prompt": task.prompt, "spec": task.spec, "candidate": c.name, "label": c.label,
                "failure_class": c.failure_class, "rationale": c.description,
                "netlist": _netlist(task, c), "produced": c.produced,
                "passed": v.passed, "verifier_detail": v.detail,
            })
        correct = next((c for c in cands if c.label == "correct"), None)
        if correct:
            chosen = {"netlist": _netlist(task, correct), "produced": correct.produced}
            for c in cands:
                if c.label == "wrong":
                    pairs.append({
                        "task_id": task.id, "category": task.category, "prompt": task.prompt,
                        "chosen": chosen,
                        "rejected": {"netlist": _netlist(task, c), "produced": c.produced},
                        "failure_class": c.failure_class, "why_rejected": c.description,
                    })
    return records, pairs


def write(out_dir: Path) -> tuple[int, int]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    records, pairs = build()
    (out_dir / "records.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n")
    (out_dir / "preference_pairs.jsonl").write_text("\n".join(json.dumps(p) for p in pairs) + "\n")
    return len(records), len(pairs)
