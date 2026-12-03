"""Reads a Retell test run into what the checks need: the conversation text, every function call with its
arguments, the transfers, and Retell's own grade."""

from __future__ import annotations

import json
import re


def _args(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    try:
        v = json.loads(raw or "{}")
        return v if isinstance(v, dict) else {}
    except (TypeError, ValueError):
        return {}


def _walk(node, out: list) -> None:
    if isinstance(node, list):
        for x in node:
            _walk(x, out)
    elif isinstance(node, dict):
        role = str(node.get("role", ""))
        if "tool_call_invocation" in role or (node.get("type") == "tool_call" and node.get("name")):
            out.append({"kind": "tool", "name": node.get("name"), "args": _args(node.get("arguments"))})
        elif role in ("agent", "user") and isinstance(node.get("content"), str):
            out.append({"kind": "say", "role": role, "text": node["content"]})
        elif "transition" in role or "tool_call_result" in role:
            pass
        else:
            for v in node.values():
                if isinstance(v, (list, dict)):
                    _walk(v, out)


def events(snapshot) -> list[dict]:
    if isinstance(snapshot, str):
        try:
            snapshot = json.loads(snapshot)
        except ValueError:
            out = []
            for line in snapshot.splitlines():
                m = re.match(r"\s*(Agent|User)\s*:\s*(.*)", line)
                if m:
                    out.append({"kind": "say", "role": m.group(1).lower(), "text": m.group(2)})
            return out
    out: list = []
    _walk(snapshot, out)
    return out


def summarize(run: dict, routes: dict[str, str]) -> dict:
    ev = events(run.get("transcript_snapshot"))
    tools = [e for e in ev if e["kind"] == "tool"]
    status = str(run.get("status", "")).lower()
    return {
        "status": status,
        "retell_passed": status in ("pass", "passed", "success", "succeeded"),
        "retell_explanation": run.get("result_explanation"),
        "calls": [{"name": t["name"], "args": t["args"]} for t in tools],
        "transfers": [routes[t["name"]] for t in tools if t["name"] in routes],
        "text": "\n".join(f"{e['role'].upper()}: {e['text']}" for e in ev if e["kind"] == "say")
                + ("\n" + "\n".join(f"[function {t['name']}({json.dumps(t['args'])})]" for t in tools) if tools else ""),
    }
