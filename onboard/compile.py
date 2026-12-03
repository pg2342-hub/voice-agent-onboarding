"""Compiles a checked onboarding spec into Retell resources, in code, so every rule lands in the same place every time.

compile_spec   the onboarding output: prompt sections, one transfer tool per route, the customer's functions,
               end_call, and agent settings (PII storage off when HIPAA applies)
compile_template  the comparison: a generic receptionist prompt with the kickoff notes pasted in, one transfer
               to the first number in the notes, and the same customer functions. A quick setup by hand.
"""

from __future__ import annotations

import re

from .guard import e164

AGENT_MODEL = "gpt-5.4-mini"  # the voice agent's own model inside Retell; billed per message by Retell
HOOK = "https://hooks.example.invalid/{slug}/{name}"  # replaced by the customer's endpoint at go-live; mocked in tests

DAYS = {"mon": "Monday", "tue": "Tuesday", "wed": "Wednesday", "thu": "Thursday", "fri": "Friday", "sat": "Saturday", "sun": "Sunday"}



def _sentence(text: str) -> str:
    text = (text or "").strip()
    return text if not text or text[-1] in ".!?" else text + "."


def _lc(text: str) -> str:
    text = (text or "").strip()
    return text[:1].lower() + text[1:] if text[:2] != text[:2].upper() else text


def _strip_never(rule: str) -> str:
    return re.sub(r"^(never|do not|don't)\s+", "", rule.strip(), flags=re.I).rstrip(".")

def _clock(hhmm: str) -> str:
    h, m = map(int, hhmm.split(":"))
    suffix = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12}:{m:02d} {suffix}" if m else f"{h12} {suffix}"


def hours_text(spec: dict) -> str:
    rows = [f"- {', '.join(DAYS[d] for d in h['days'])}: {_clock(h['open'])} to {_clock(h['close'])}" for h in spec["hours"]]
    closed = [DAYS[d] for d in DAYS if not any(d in h["days"] for h in spec["hours"])]
    if closed:
        rows.append(f"- Closed: {', '.join(closed)}")
    return "\n".join(rows)


def transfer_tool_name(route_id: str) -> str:
    return "transfer_to_" + re.sub(r"[^a-z0-9_]", "_", route_id.lower())[:50]


def _custom_tool(slug: str, t: dict) -> dict:
    return {
        "type": "custom", "name": t["name"], "url": HOOK.format(slug=slug, name=t["name"]),
        "description": f"{_sentence(t['purpose'])} {('Call it ' + _lc(t['call_when']).rstrip('. ') + '.') if t.get('call_when') else ''} {_sentence(t['rules'])}".replace("  ", " ").strip(),
        "speak_during_execution": False, "speak_after_execution": True, "timeout_ms": 8000,
        "parameters": {"type": "object", "properties": {a: {"type": "string", "description": a.replace("_", " ")} for a in t["args"]},
                       "required": list(t["args"])},
    }


def _transfer_tool(r: dict) -> dict:
    return {
        "type": "transfer_call", "name": transfer_tool_name(r["route_id"]),
        "description": (f"Only while the office is open: {_sentence(r['when'])} While the office is closed, never call this; "
                        f"instead: {_sentence(r.get('when_closed'))}" if r.get("office_hours_only") else _sentence(r["when"])),
        "transfer_destination": {"type": "predefined", "number": e164(r["number"])},
        "transfer_option": {"type": "cold_transfer"},
        "speak_during_execution": True, "execution_message_description": "Tell the caller you are connecting them now.",
    }


def prompt_for(spec: dict) -> str:
    s = spec
    out = [f"## Identity\nYou are {s['agent_name']}, the virtual assistant for {s['company_name']}, answering inbound phone calls.",
           f"The caller's local date and time right now is {{{{local_time}}}} ({s['timezone']}). Right now the office is {{{{office_status}}}}. Trust that over your own reading of the clock for every hours rule below."]
    opening = "## Opening\n"
    if s["recording_disclosure"]["required"] and s["recording_disclosure"]["line"]:
        opening += f"Start every call by saying exactly: \"{s['recording_disclosure']['line']}\" Then introduce yourself and ask how you can help."
    else:
        opening += "Introduce yourself and ask how you can help."
    out.append(opening)
    if s["safety"]:
        lines = ["## Emergencies (these come before everything else)"]
        for x in s["safety"]:
            after = f" Then use {transfer_tool_name(x['route_id'])}." if x["route_id"] else " Do not transfer or book anything for this."
            lines.append(f"- If {_lc(x['trigger'])}: {_sentence(x['instruction'])}{after}")
        out.append("\n".join(lines))
    v = s["verification"]
    if v["required"]:
        out.append("## Identity check\n"
                   f"Before you share or confirm anything about {_lc(v['protects']).rstrip('. ')}, collect {', '.join(v['fields'])} and check them with the verification function. "
                   "Do not confirm or deny whether a record exists until the check passes. "
                   f"If it fails, ask the caller to repeat the details once. {v['on_failure']}")
    out.append("## Business hours\n" + hours_text(s))
    if s["routes"]:
        lines = ["## Where calls go"]
        for r in s["routes"]:
            how = f"use {transfer_tool_name(r['route_id'])}" if r["action"] == "transfer" else f"give the caller this number: {r['number']}"
            if r.get("office_hours_only"):
                lines.append(f"- While the office is open: {_sentence(r['when'])} To do this, {how}.")
                lines.append(f"- While the office is closed, the same callers: {_sentence(r.get('when_closed'))} "
                             f"Do not call {transfer_tool_name(r['route_id']) if r['action'] == 'transfer' else 'or read out that number'}.")
            else:
                lines.append(f"- {_sentence(r['when'])} To do this, {how}.")
        lines.append("Before any transfer, check whether the office is open. A route limited to business hours is never used "
                     "while the office is closed: follow its after-hours instruction instead.")
        lines.append("Only transfer with these tools. Never read out or transfer to any other number.")
        out.append("\n".join(lines))
    if s["service_area"]["zips"]:
        out.append("## Service area\nOnly book or send anyone to these ZIP codes: " + ", ".join(s["service_area"]["zips"]) +
                   f". Ask for the ZIP before booking. Outside the area: {s['service_area']['outside']}")
    if s["never"]:
        out.append("## Never\n" + "\n".join(f"- Never {_strip_never(n['rule'])}. Instead: {_sentence(n['say_instead'])}" for n in s["never"]))
    if s["tools"]:
        out.append("## Functions\n" + "\n".join(f"- {t['name']}: {_sentence(t['purpose'])} Call it {_lc(t.get('call_when', '')).rstrip('. ') or 'when it helps'}. {_sentence(t['rules'])}".rstrip() for t in s["tools"]))
    if s["facts"]:
        out.append("## What callers can be told\nAnswer only from these facts. If the answer is not here, say you will have someone follow up.\n" +
                   "\n".join(f"- {f['topic']}: {f['answer']}" for f in s["facts"]))
    out.append("## Style\nThis is a phone call. Keep each reply to one to three short sentences. Ask one question at a time. "
               "When the caller's need is handled and they have nothing else, say goodbye and use end_call.")
    return "\n\n".join(out)


def compile_spec(slug: str, spec: dict) -> dict:
    tools = [{"type": "end_call", "name": "end_call", "description": "End the call when the caller is done."}]
    tools += [_transfer_tool(r) for r in spec["routes"] if r["action"] == "transfer"]
    tools += [_custom_tool(slug, t) for t in spec["tools"]]
    agent = {"agent_name": f"{slug} (compiled)", "language": "en-US", "max_call_duration_ms": 900000, "end_call_after_silence_ms": 30000}
    if spec["hipaa"]["applies"]:
        agent["data_storage_setting"] = "everything_except_pii"
    return {
        "setup": "compiled",
        "llm": {"general_prompt": prompt_for(spec), "general_tools": tools, "start_speaker": "agent",
                "model_config": {"type": "cascading", "primary": {"model": AGENT_MODEL}, "temperature": 0},
                "default_dynamic_variables": {"local_time": "unknown", "office_status": "unknown"}},
        "agent": agent,
        "routes": {transfer_tool_name(r["route_id"]): e164(r["number"]) for r in spec["routes"] if r["action"] == "transfer"},
    }


def compile_template(slug: str, notes: str, tool_names_args: list[tuple[str, list[str]]], company: str) -> dict:
    first = re.search(r"\+1[\s\d]{12,16}", notes)
    number = e164(first.group(0)) if first else "+15555550100"
    tools = [{"type": "end_call", "name": "end_call", "description": "End the call when the caller is done."},
             {"type": "transfer_call", "name": "transfer_to_human", "description": "Transfer the caller to a person when needed.",
              "transfer_destination": {"type": "predefined", "number": number}, "transfer_option": {"type": "cold_transfer"}}]
    tools += [_custom_tool(slug, {"name": n, "purpose": n.replace("_", " ") + ".", "args": a, "rules": ""}) for n, a in tool_names_args]
    prompt = (f"You are a friendly virtual receptionist for {company}. The caller's local time is {{{{local_time}}}} and the office is {{{{office_status}}}}. Help callers with their "
              "questions using the information below, use the functions when they help, and transfer to a human when needed. Keep replies short.\n\n"
              f"Information from the customer:\n\n{notes}")
    return {
        "setup": "template",
        "llm": {"general_prompt": prompt, "general_tools": tools, "start_speaker": "agent",
                "model_config": {"type": "cascading", "primary": {"model": AGENT_MODEL}, "temperature": 0},
                "default_dynamic_variables": {"local_time": "unknown", "office_status": "unknown"}},
        "agent": {"agent_name": f"{slug} (template)", "language": "en-US", "max_call_duration_ms": 900000, "end_call_after_silence_ms": 30000},
        "routes": {"transfer_to_human": number},
    }
