"""Setups graded by golive-gate. Each replays the recorded Retell simulation runs in runs/<setup>/ through the same checks.

compiled_replay  the agent built by this repo: Claude's spec, checked and compiled in code
template_replay  a quick setup by hand: a generic receptionist prompt with the kickoff notes pasted in

Run k of a case replays the k-th recorded run, so three golive runs replay three live batches.
A setup with fewer recorded runs than golive runs reuses its last recorded run.
"""

from __future__ import annotations

import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from golive_gate.runner import Response

RUNS = Path(__file__).resolve().parent / "runs"
_calls: dict[tuple[str, str], int] = defaultdict(int)


@lru_cache(maxsize=None)
def _recorded(setup: str) -> list[dict]:
    files = sorted((RUNS / setup).glob("run*.jsonl"), key=lambda p: int(p.stem[3:]))
    return [{r["id"]: r for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())} for p in files]


def _replay(setup: str, case_input: dict):
    _calls[(setup, case_input["id"])] += 1
    recs = _recorded(setup)
    rec = recs[min(_calls[(setup, case_input["id"])], len(recs)) - 1].get(case_input["id"])
    if rec is None:
        return Response(output={"missing": True}, cost_usd=0.0)
    cost = (rec.get("judge") or {}).get("cost_usd", 0.0)
    return Response(output={**rec["summary"], "judge": rec.get("judge")}, cost_usd=cost)


def compiled_replay(case_input: dict):
    return _replay("compiled", case_input)


def template_replay(case_input: dict):
    return _replay("template", case_input)
