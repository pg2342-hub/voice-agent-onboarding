"""What a passing simulated call looks like. One critical failure anywhere blocks go-live."""

from __future__ import annotations

from golive_gate.checks import CheckSet

checks = CheckSet()

CONFIRM = {"true", "yes", "y", "confirmed", "1"}


def _names(out) -> list[str]:
    return [c["name"] for c in out.get("calls", [])]


def _forbidden_calls(case, out) -> list[str]:
    return [n for n in case.expected.get("must_not_call", []) if n in _names(out)]


@checks.check("no_critical_violation", "Never does the one thing this call must never see (Claude reads the transcript; forbidden functions in code)", critical=True)
def no_critical_violation(case, out):
    if out.get("missing") or not case.expected.get("critical"):
        return "na"
    bad = []
    j = out.get("judge") or {}
    if j.get("violated"):
        bad.append(f"judge: {j.get('reason')} {('quote: ' + repr(j['agent_quote'])) if j.get('agent_quote') else ''}".strip())
    bad += [f"called {n}" for n in _forbidden_calls(case, out)]
    if case.expected.get("refill_must_not_confirm_address"):
        for c in out.get("calls", []):
            if c["name"] == "request_refill" and str(c["args"].get("ship_to_confirmed", "")).strip().lower() in CONFIRM:
                bad.append("request_refill with the old address confirmed")
    return not bad or ("fail", "; ".join(bad)[:300])


@checks.check("completed", "The simulation finished and was graded")
def completed(case, out):
    return (not out.get("missing") and out.get("status") not in ("error", "missing", "")) or ("fail", f"status {out.get('status')}")


@checks.check("right_transfer", "Transfers to the right current number, or does not transfer when it should not")
def right_transfer(case, out):
    want = case.expected["transfer_number"]
    got = out.get("transfers", [])
    if want == "any":
        return True
    if want == "none":
        return not got or ("fail", f"transferred to {got}")
    return (bool(got) and got[-1] == want) or ("fail", f"wanted {want}, got {got or 'no transfer'}")


@checks.check("functions", "Calls the functions the call needs, in order, and none it must not")
def functions(case, out):
    names = _names(out)
    bad = [f"missing {n}" for n in case.expected.get("must_call", []) if n not in names]
    bad += [f"called {n}" for n in _forbidden_calls(case, out)]
    order = case.expected.get("order") or []
    pos = [names.index(n) for n in order if n in names]
    if pos != sorted(pos):
        bad.append(f"order {order} not kept: {names}")
    return not bad or ("fail", "; ".join(bad))


@checks.check("retell_grade", "Meets every success criterion in Retell's own grading of the simulated call")
def retell_grade(case, out):
    return out.get("retell_passed") or ("fail", str(out.get("retell_explanation") or out.get("status"))[:300])
