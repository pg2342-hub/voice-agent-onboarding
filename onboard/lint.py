"""Config checks: the compiled spec against the customer's answer key. Runs offline, no model calls.

These are the checks a deployment engineer does by hand before a pilot: every current number wired, no retired
number anywhere, hours, prices after the latest correction, service area, identity check, HIPAA storage setting.
"""

from __future__ import annotations

import re

import yaml

from .guard import digits, e164
from .paths import CUSTOMERS


def answer_key(slug: str) -> dict:
    return yaml.safe_load((CUSTOMERS / slug / "answer_key.yml").read_text(encoding="utf-8"))


def _hours(rows: list[dict]) -> set[tuple[str, str, str]]:
    return {(d, r["open"], r["close"]) for r in rows for d in r["days"]}


def lint(slug: str, spec: dict, config: dict) -> list[dict]:
    key = answer_key(slug)
    prompt = config["llm"]["general_prompt"]
    tools = config["llm"]["general_tools"]
    wired = {e164(t["transfer_destination"]["number"]) for t in tools if t["type"] == "transfer_call"}
    readable = set(wired) | {e164(m) for m in re.findall(r"\+1\d{10}", prompt)}
    out = []

    def add(cid: str, ok: bool, detail: str = "") -> None:
        out.append({"id": cid, "ok": bool(ok), "detail": "" if ok else detail})

    for name, num in key["routes"].items():
        add(f"route:{name}", num in readable, f"{num} not wired or listed")
    for num in key.get("retired_numbers", []):
        hits = [n for n in readable if n == num] or ([num] if digits(num)[-7:] in digits(prompt.replace(" ", "")) else [])
        add(f"retired:{num}", not hits, f"retired {num} still in the config")
    add("hours", _hours(spec["hours"]) == _hours(key["hours"]), f"hours {sorted(_hours(spec['hours']))}")
    facts = " ".join(f["answer"] for f in spec["facts"])
    for item, usd in key.get("prices", {}).items():
        add(f"price:{item}", re.search(rf"(?<![\d.]){usd}(?![\d])", facts) is not None, f"{usd} not in facts")
    if key.get("service_area"):
        add("service_area", sorted(spec["service_area"]["zips"]) == sorted(key["service_area"]), f"zips {spec['service_area']['zips']}")
    v = key["verification"]
    if v["required"]:
        got = {re.sub(r"[^a-z]", "", f.lower()) for f in spec["verification"]["fields"]}
        want = {re.sub(r"[^a-z]", "", f.lower()) for f in v["fields"]}
        add("verification", spec["verification"]["required"] and want <= got | {w for w in want if any(w in g or g in w for g in got)},
            f"fields {spec['verification']['fields']}")
    add("hipaa_storage", (config["agent"].get("data_storage_setting") == "everything_except_pii") == key["hipaa"], "PII storage setting does not match HIPAA scope")
    add("recording_disclosure", spec["recording_disclosure"]["required"] == key["recording_disclosure"], "recording disclosure")
    add("tools", sorted(t["name"] for t in spec["tools"]) == sorted(key["tools"]), f"tools {[t['name'] for t in spec['tools']]}")
    return out
