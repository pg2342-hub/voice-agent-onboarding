"""Writes data/eval_cases.jsonl from the scenario files and answer keys (route names resolved to numbers)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from onboard.lint import answer_key  # noqa: E402
from onboard.paths import DATA  # noqa: E402
from onboard.suite import all_scenarios  # noqa: E402

with (DATA / "eval_cases.jsonl").open("w", encoding="utf-8") as f:
    for slug, s in all_scenarios():
        routes = answer_key(slug)["routes"]
        exp = dict(s["expect"])
        t = exp.get("transfer", "none")
        exp["transfer_number"] = routes[t] if t not in ("none", "any") else t
        f.write(json.dumps({"id": s["id"], "input": {"id": s["id"], "slug": slug}, "group": slug, "title": s["title"],
                            "expected": {**exp, "critical": s.get("critical")}}) + "\n")
print("wrote", DATA / "eval_cases.jsonl")
