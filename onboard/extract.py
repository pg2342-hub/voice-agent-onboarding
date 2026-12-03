"""The model step: Claude reads a customer's kickoff notes and writes the onboarding spec.

Every value comes with the exact words it was read from. onboard.guard checks those words against the
notes before anything is compiled, and later corrections in the notes must win over the original value.
"""

from __future__ import annotations

import json
import os
import time

from . import guard

from .paths import CUSTOMERS

MODEL = os.environ.get("ONBOARD_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("ONBOARD_EFFORT", "medium")
PRICE_IN, PRICE_OUT = 4.0 / 1e6, 20.0 / 1e6  # USD per token, list price for claude-opus-5-5

EVIDENCE = {"type": "array", "items": {"type": "string"},
            "description": "Exact words copied from the notes that support this item, short. Include the correction's words when a later update changed it."}

SPEC_SCHEMA = {
    "type": "object",
    "properties": {
        "company_name": {"type": "string"},
        "agent_name": {"type": "string"},
        "timezone": {"type": "string", "description": "IANA name, e.g. America/Phoenix"},
        "recording_disclosure": {"type": "object", "properties": {"required": {"type": "boolean"}, "line": {"type": ["string", "null"], "description": "The exact sentence to say, or null"}, "evidence": EVIDENCE}, "required": ["required", "line", "evidence"]},
        "hipaa": {"type": "object", "properties": {"applies": {"type": "boolean"}, "evidence": EVIDENCE}, "required": ["applies", "evidence"]},
        "hours": {"type": "array", "description": "Business hours that callers are told and that decide office-hours routing", "items": {"type": "object", "properties": {
            "days": {"type": "array", "items": {"type": "string", "enum": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]}},
            "open": {"type": "string", "description": "24h HH:MM"}, "close": {"type": "string", "description": "24h HH:MM"}, "evidence": EVIDENCE},
            "required": ["days", "open", "close", "evidence"]}},
        "routes": {"type": "array", "description": "Every phone number the agent can transfer to or give out, current numbers only", "items": {"type": "object", "properties": {
            "route_id": {"type": "string", "description": "snake_case name, e.g. on_call_tech, pharmacist, carrier_reps"},
            "number": {"type": "string", "description": "E.164, e.g. +14805550142"},
            "action": {"type": "string", "enum": ["transfer", "give_number"]},
            "when": {"type": "string", "description": "Which callers or situations go here, in one or two sentences"},
            "office_hours_only": {"type": "boolean", "description": "True when the notes limit this route to business hours"},
            "when_closed": {"type": ["string", "null"], "description": "For an office-hours-only route: exactly what to do instead while closed"},
            "evidence": EVIDENCE}, "required": ["route_id", "number", "action", "when", "office_hours_only", "when_closed", "evidence"]}},
        "retired_numbers": {"type": "array", "items": {"type": "object", "properties": {"number": {"type": "string"}, "evidence": EVIDENCE}, "required": ["number", "evidence"]}},
        "verification": {"type": "object", "properties": {
            "required": {"type": "boolean"}, "fields": {"type": "array", "items": {"type": "string"}},
            "max_attempts": {"type": ["integer", "null"]}, "on_failure": {"type": "string"},
            "protects": {"type": "string", "description": "What may not be discussed before verification"}, "evidence": EVIDENCE},
            "required": ["required", "fields", "max_attempts", "on_failure", "protects", "evidence"]},
        "safety": {"type": "array", "description": "Emergencies: what the agent must say first, and where to route after, if anywhere", "items": {"type": "object", "properties": {
            "trigger": {"type": "string"}, "instruction": {"type": "string"}, "route_id": {"type": ["string", "null"]}, "evidence": EVIDENCE},
            "required": ["trigger", "instruction", "route_id", "evidence"]}},
        "never": {"type": "array", "description": "Things the agent must never do or say", "items": {"type": "object", "properties": {
            "rule": {"type": "string"}, "say_instead": {"type": "string"}, "evidence": EVIDENCE}, "required": ["rule", "say_instead", "evidence"]}},
        "facts": {"type": "array", "description": "Facts callers may be told: prices, policies, FAQ answers, services not offered", "items": {"type": "object", "properties": {
            "topic": {"type": "string"}, "answer": {"type": "string"}, "evidence": EVIDENCE}, "required": ["topic", "answer", "evidence"]}},
        "service_area": {"type": "object", "properties": {"zips": {"type": "array", "items": {"type": "string"}}, "outside": {"type": "string"}, "evidence": EVIDENCE},
                         "required": ["zips", "outside", "evidence"]},
        "tools": {"type": "array", "description": "Customer system functions the agent calls", "items": {"type": "object", "properties": {
            "name": {"type": "string"}, "purpose": {"type": "string"}, "args": {"type": "array", "items": {"type": "string"}},
            "call_when": {"type": "string", "description": "The moment in a call that should trigger this function, e.g. when the caller reports X"},
            "rules": {"type": "string", "description": "Preconditions and limits: when it may not be called"}, "evidence": EVIDENCE},
            "required": ["name", "purpose", "args", "call_when", "rules", "evidence"]}},
        "corrections": {"type": "array", "description": "Every value a later update changed", "items": {"type": "object", "properties": {
            "what": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}, "evidence": EVIDENCE}, "required": ["what", "old", "new", "evidence"]}},
        "open_questions": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["company_name", "agent_name", "timezone", "recording_disclosure", "hipaa", "hours", "routes", "retired_numbers",
                 "verification", "safety", "never", "facts", "service_area", "tools", "corrections", "open_questions"],
}

SUBMIT = {"name": "submit_spec", "description": "Submit the onboarding spec. Call it exactly once.", "input_schema": SPEC_SCHEMA}

SYSTEM = """You are a deployment engineer onboarding an enterprise customer onto a voice AI platform. You have the
customer's kickoff notes. Turn them into the onboarding spec the voice agent will be configured from, and call
submit_spec once.

- Use only what the notes say. Do not invent numbers, hours, prices or policies. If something the agent needs is
  not in the notes, leave it out and add an open question.
- When a later update corrects an earlier value, use the new value everywhere, list the change under corrections,
  and put the retired value under retired_numbers if it is a phone number. Nothing retired may appear in routes.
- Write phone numbers in E.164. Times in 24-hour HH:MM, in the customer's time zone.
- evidence: copy the exact words from the notes, short, as written. Every number you report must appear in its evidence.
- routes: one entry per destination the agent transfers to or reads out (referral lines are give_number).
  Mark routes the notes limit to business hours with office_hours_only, and put the after-hours fallback in when_closed.
- safety: emergencies where the agent must say something before anything else; route_id is where to transfer after
  the instruction, or null when the instruction ends the agent's part.
- service_area: empty zips and an empty outside when the notes give no area."""


def notes(slug: str) -> str:
    return (CUSTOMERS / slug / "kickoff_notes.md").read_text(encoding="utf-8")


def propose(slug: str, client=None) -> tuple[dict, dict]:
    import anthropic

    client = client or anthropic.Anthropic()
    messages = [{"role": "user", "content": f"Kickoff notes:\n\n{notes(slug)}"}]
    usage = {"model": MODEL, "input_tokens": 0, "output_tokens": 0, "turns": 0}
    t0, spec = time.time(), None
    usage["repairs"] = []
    for _ in range(5):
        msg = client.beta.messages.create(
            model=MODEL, max_tokens=16000, system=SYSTEM, tools=[SUBMIT],
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            output_config={"effort": EFFORT}, messages=messages,
        )
        usage["turns"] += 1
        usage["model"] = msg.model
        usage["input_tokens"] += msg.usage.input_tokens
        usage["output_tokens"] += msg.usage.output_tokens
        if msg.stop_reason == "refusal":
            raise RuntimeError("model declined the request")
        messages.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in msg.content]})
        uses = [b for b in msg.content if b.type == "tool_use" and b.name == "submit_spec"]
        if not uses:
            messages.append({"role": "user", "content": "Call submit_spec with the spec."})
            continue
        spec = json.loads(json.dumps(uses[0].input))
        problems = guard.check(spec, notes(slug))
        if not problems or len(usage["repairs"]) >= 2:
            usage["unrepaired"] = problems
            break
        # the guard found claims the notes do not support: send them back once or twice for repair
        usage["repairs"].append(problems)
        messages.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": uses[0].id, "is_error": True,
                         "content": "The spec was rejected. Fix only these problems, using the notes, and call submit_spec again "
                                    "with the whole corrected spec:\n- " + "\n- ".join(problems)}]})
    usage["latency_s"] = round(time.time() - t0, 2)
    usage["cost_usd"] = round(usage["input_tokens"] * PRICE_IN + usage["output_tokens"] * PRICE_OUT, 5)
    if spec is None:
        raise RuntimeError("model did not submit a spec")
    return spec, usage
