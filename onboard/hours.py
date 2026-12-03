"""Is the office open right now? Plain code, not the model's calendar math.

In production this runs in the inbound-call webhook that sets the call's dynamic variables, so the agent is told
"open" or "closed" for the customer's own time zone. The simulations pass the same value for each scenario's clock.
"""

from __future__ import annotations

from datetime import datetime

DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def parse_local(text: str) -> datetime:
    return datetime.strptime(text.strip(), "%A, %B %d, %Y, %I:%M %p")


def is_open(spec: dict, when: datetime) -> bool:
    day, hhmm = DAY_KEYS[when.weekday()], when.strftime("%H:%M")
    return any(day in h["days"] and h["open"] <= hhmm < h["close"] for h in spec["hours"])


def office_status(spec: dict, local_time: str) -> str:
    return "open (inside business hours)" if is_open(spec, parse_local(local_time)) else "closed (outside business hours)"
