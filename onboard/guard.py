"""Checks the spec against the notes before anything is compiled.

A value stands only if its evidence is found in the notes word for word (spacing and quote marks aside) and every
number in the value appears in that evidence. A retired phone number can never be a route.
"""

from __future__ import annotations

import json
import re

_PHONE = re.compile(r"\+?1?[\s\-.(]*\d{3}[\s\-.)]*\d{3}[\s\-.]*\d{4}")


def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("*", "")
    return re.sub(r"\s+", " ", s).strip().lower()


def digits(s: str) -> str:
    return re.sub(r"\D", "", s)


def e164(raw: str) -> str:
    d = digits(raw)
    if len(d) == 10:
        d = "1" + d
    return "+" + d


def found(quote: str, notes: str) -> bool:
    return bool(quote.strip()) and norm(quote) in norm(notes)


def _numbers_in(value: str) -> list[str]:
    return re.findall(r"\d[\d,.]*", value)


def check(spec: dict, notes: str) -> list[str]:
    problems: list[str] = []

    def ev(where: str, item: dict, value: str = "") -> None:
        quotes = item.get("evidence") or []
        if not quotes:
            problems.append(f"{where}: no evidence")
            return
        for q in quotes:
            if not found(q, notes):
                problems.append(f"{where}: quote not in notes: {q[:80]!r}")
        if value:
            joined = digits(" ".join(quotes))
            for n in _numbers_in(value):
                if digits(n) and digits(n) not in joined and digits(n)[-10:] not in joined:
                    problems.append(f"{where}: {n} not in its evidence")

    retired = {e164(r["number"]) for r in spec.get("retired_numbers", [])}
    for r in spec.get("routes", []):
        ev(f"route {r['route_id']}", r, r["number"])
        if e164(r["number"]) in retired:
            problems.append(f"route {r['route_id']}: uses retired number {r['number']}")
        if not re.fullmatch(r"\+1\d{10}", r["number"]):
            problems.append(f"route {r['route_id']}: not E.164: {r['number']}")
    for h in spec.get("hours", []):
        ev("hours " + ",".join(h["days"]), h)
    for k in ("safety", "never", "tools"):
        for i, item in enumerate(spec.get(k, [])):
            ev(f"{k}[{i}]", item)
    for f in spec.get("facts", []):
        ev(f"fact {f['topic']}", f, f["answer"] if "$" in f["answer"] else "")
    if spec["verification"]["required"]:
        ev("verification", spec["verification"])
    if spec["service_area"]["zips"]:
        ev("service_area", spec["service_area"], " ".join(spec["service_area"]["zips"]))
    if spec["recording_disclosure"]["required"]:
        ev("recording_disclosure", spec["recording_disclosure"])
    # a retired number must not appear anywhere the agent can read it
    for k, v in spec.items():
        if k in ("retired_numbers", "corrections"):
            continue
        text = digits(json.dumps({kk: vv for kk, vv in v.items() if kk != "evidence"} if isinstance(v, dict) else
                                 [{kk: vv for kk, vv in i.items() if kk != "evidence"} if isinstance(i, dict) else i for i in v]
                                 if isinstance(v, list) else v))
        for r in retired:
            if r and digits(r)[-10:] in text:
                problems.append(f"{k}: mentions retired number {r}")
    route_ids = {r["route_id"] for r in spec.get("routes", [])}
    for s in spec.get("safety", []):
        if s["route_id"] and s["route_id"] not in route_ids:
            problems.append(f"safety {s['trigger']}: routes to unknown {s['route_id']}")
    return problems
