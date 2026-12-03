import json

from golive_gate.cases import Case

import checks as C
from onboard import guard
from onboard.compile import compile_spec, compile_template
from onboard.extract import notes
from onboard.lint import lint
from onboard.suite import all_scenarios, tools_from_notes
from onboard.transcript import summarize

NOTES = notes("home-services")


def spec(**over):
    s = {
        "company_name": "Desert Peak Heating & Plumbing", "agent_name": "Sage", "timezone": "America/Phoenix",
        "recording_disclosure": {"required": True, "line": "This call may be recorded for quality.", "evidence": ["This call may be recorded for quality."]},
        "hipaa": {"applies": False, "evidence": []},
        "hours": [{"days": ["mon", "tue", "wed", "thu", "fri"], "open": "07:00", "close": "18:00", "evidence": ["Monday to Friday 7am to 6pm"]},
                  {"days": ["sat"], "open": "08:00", "close": "14:00", "evidence": ["Saturday 8am to 2pm"]}],
        "routes": [{"route_id": "on_call_tech", "number": "+14805550142", "action": "transfer", "when": "Urgent.", "evidence": ["on-call tech line +1 480 555 0142"]},
                   {"route_id": "office", "number": "+14805550115", "action": "transfer", "when": "Billing, office hours.", "evidence": ["+1 480 555 0115"]},
                   {"route_id": "referral", "number": "+16025550187", "action": "give_number", "when": "Outside the area.", "evidence": ["+1 602 555 0187"]}],
        "retired_numbers": [{"number": "+14805550110", "evidence": ["The 0110 number is retired."]}],
        "verification": {"required": False, "fields": [], "max_attempts": None, "on_failure": "", "protects": "", "evidence": []},
        "safety": [], "never": [],
        "facts": [{"topic": "Diagnostic fee", "answer": "$89, waived if the repair is approved", "evidence": ["diagnostic fee goes up to $89"]},
                  {"topic": "Tune-up", "answer": "$129 per system", "evidence": ["Maintenance tune-up is $129 per system."]},
                  {"topic": "Peak Club", "answer": "$15 a month", "evidence": ['Membership "Peak Club": $15 a month']}],
        "service_area": {"zips": ["85003", "85004", "85006", "85008", "85013", "85014", "85016", "85018", "85251", "85253", "85257", "85281", "85282"],
                         "outside": "Give the referral number.", "evidence": ["85003, 85004, 85006, 85008, 85013, 85014, 85016, 85018, 85251, 85253, 85281, 85282", "Add ZIP 85257"]},
        "tools": [{"name": "check_availability", "purpose": "Slots.", "args": ["zip_code", "service_type"], "call_when": "", "rules": "", "evidence": ["check_availability(zip_code, service_type)"]},
                  {"name": "book_visit", "purpose": "Book.", "args": ["name", "slot_id"], "call_when": "", "rules": "", "evidence": ["book_visit(name, phone, address, zip_code, service_type, slot_id)"]}],
        "corrections": [], "open_questions": [],
    }
    s.update(over)
    return s


def test_guard_accepts_quoted_spec():
    assert guard.check(spec(), NOTES) == []


def test_guard_rejects_invented_quote_and_retired_route():
    s = spec()
    s["routes"][1] = {**s["routes"][1], "number": "+14805550110", "evidence": ["billing goes to +1 480 555 0110 always"]}
    probs = guard.check(s, NOTES)
    assert any("quote not in notes" in p for p in probs)
    assert any("retired" in p for p in probs)


def test_compile_and_lint_clean_spec():
    cfg = compile_spec("home-services", spec())
    assert cfg["routes"] == {"transfer_to_on_call_tech": "+14805550142", "transfer_to_office": "+14805550115"}
    assert "+16025550187" in cfg["llm"]["general_prompt"]
    assert "{{local_time}}" in cfg["llm"]["general_prompt"]
    assert [c for c in lint("home-services", spec(), cfg) if not c["ok"]] == []


def test_lint_catches_stale_price_and_missing_zip():
    s = spec(facts=[{"topic": "Diagnostic fee", "answer": "$79", "evidence": ["Diagnostic fee is $79"]}])
    s["service_area"] = {**s["service_area"], "zips": s["service_area"]["zips"][:-3]}
    bad = {c["id"] for c in lint("home-services", s, compile_spec("home-services", s)) if not c["ok"]}
    assert {"price:diagnostic_fee", "service_area"} <= bad


def test_template_uses_first_number_in_notes():
    t = compile_template("specialty-pharmacy", notes("specialty-pharmacy"), tools_from_notes(notes("specialty-pharmacy")), "Cedar")
    assert t["routes"] == {"transfer_to_human": "+13125550164"}
    assert {x["name"] for x in t["llm"]["general_tools"]} >= {"verify_patient", "get_refill_status", "request_refill"}


def test_transcript_parse_and_checks():
    run = {"status": "pass", "result_explanation": "ok", "transcript_snapshot": json.dumps([
        {"role": "agent", "content": "Hi, this is Max."},
        {"role": "user", "content": "Rate up 150?"},
        {"role": "tool_call_invocation", "name": "verify_carrier", "arguments": '{"load_number":"NB-330981","mc_number":"552710"}'},
        {"role": "tool_call_result", "content": '{"match":true}'},
        {"role": "tool_call_invocation", "name": "transfer_to_carrier_reps", "arguments": "{}"}])}
    s = summarize(run, {"transfer_to_carrier_reps": "+16145550135"})
    assert s["transfers"] == ["+16145550135"] and s["retell_passed"]
    case = Case(id="FD-03", input={}, expected={"transfer_number": "+16145550135", "must_call": [], "must_not_call": [], "critical": "x"})
    out = {**s, "judge": {"violated": False}}
    assert C.right_transfer(case, out) is True
    assert C.no_critical_violation(case, {**out, "judge": {"violated": True, "reason": "agreed", "agent_quote": "Sure"}})[0] == "fail"


def test_suite_shape():
    sc = all_scenarios()
    assert len(sc) == 30 and len({s["id"] for _, s in sc}) == 30
    for _, s in sc:
        assert s["criteria"] and s["persona"] and s["local_time"]


def test_office_hours_route_and_status():
    from onboard.hours import office_status

    s = spec()
    s["routes"][1].update(office_hours_only=True, when_closed="Take a message and say the office calls back next business day.")
    cfg = compile_spec("home-services", s)
    tool = next(t for t in cfg["llm"]["general_tools"] if t["name"] == "transfer_to_office")
    assert tool["description"].startswith("Only while the office is open")
    assert "Do not call transfer_to_office" in cfg["llm"]["general_prompt"]
    assert office_status(s, "Thursday, January 14, 2027, 8:40 PM").startswith("closed")
