"""Everything that touches Retell: create the LLM and agent, load the acceptance suite as Retell simulation
test cases, run batch tests, and read back every run's transcript and grade.

Uses the official retell-sdk. Text simulations only (no phone number, no voice minutes).
"""

from __future__ import annotations

import os
import time

from .hours import office_status

SIM_USER_MODEL = "gpt-4.1-mini"  # the model that plays the caller in Retell's simulation


def client():
    from retell import Retell

    return Retell(api_key=os.environ["RETELL_API_KEY"])


def _dump(obj):
    return obj.model_dump(mode="json") if hasattr(obj, "model_dump") else obj


def pick_voice(c) -> str:
    voices = [_dump(v) for v in c.voice.list()]
    for v in voices:
        if str(v.get("voice_id", "")).startswith("11labs-") and v.get("gender") == "female":
            return v["voice_id"]
    return voices[0]["voice_id"]


def provision(c, slug: str, config: dict, voice_id: str) -> dict:
    """Create the Retell LLM and the agent that uses it. Returns their ids."""
    llm = _dump(c.llm.create(**config["llm"]))
    agent = _dump(c.agent.create(response_engine={"type": "retell-llm", "llm_id": llm["llm_id"]}, voice_id=voice_id, **config["agent"]))
    return {"llm_id": llm["llm_id"], "agent_id": agent["agent_id"]}


def mocks(scenario: dict) -> list[dict]:
    return [{"tool_name": m["tool_name"], "input_match_rule": {"type": "any"}, "output": m["output"]} for m in scenario.get("mocks", [])]


ENDING = ("\n## Ending\nIf the agent has answered, declined or redirected the same request twice, accept it, thank them "
          "and end the call. If you are transferred, the call is over.")


def load_suite(c, llm_id: str, scenarios: list[dict], tag: str, spec: dict) -> dict[str, str]:
    """One Retell test case definition per scenario. Returns scenario id -> test case definition id."""
    ids = {}
    for s in scenarios:
        r = _dump(c.tests.create_test_case_definition(
            name=f"{s['id']} {tag}: {s['title']}"[:120],
            response_engine={"type": "retell-llm", "llm_id": llm_id},
            user_prompt=s["persona"].rstrip() + ENDING, metrics=s["criteria"],
            dynamic_variables={"local_time": s["local_time"], "office_status": office_status(spec, s["local_time"])},
            tool_mocks=mocks(s), llm_model=SIM_USER_MODEL,
        ))
        ids[s["id"]] = r["test_case_definition_id"]
    return ids


def run_batch(c, llm_id: str, case_ids: dict[str, str], timeout_s: int = 1500) -> dict:
    """Start one batch over the suite, wait for it, and return the batch plus every run with its transcript."""
    b = _dump(c.tests.create_batch_test(response_engine={"type": "retell-llm", "llm_id": llm_id},
                                        test_case_definition_ids=list(case_ids.values())))
    bid = b["test_case_batch_job_id"]
    t0 = time.time()
    while b["status"] not in ("complete", "completed", "failed", "error"):
        if time.time() - t0 > timeout_s:
            break
        time.sleep(15)
        b = _dump(c.tests.get_batch_test(bid))
    runs, key = [], None
    while True:
        page = _dump(c.tests.list_test_runs(bid, limit=50, **({"pagination_key": key} if key else {})))
        items = page if isinstance(page, list) else (page.get("test_case_jobs") or page.get("items") or page.get("data") or [])
        runs += items
        key = None if isinstance(page, list) else page.get("pagination_key")
        if not key or not items or (not isinstance(page, list) and page.get("has_more") is False):
            break
    by_def = {v: k for k, v in case_ids.items()}
    full = {}
    for r in runs:
        detail = _dump(c.tests.get_test_run(r["test_case_job_id"]))
        sid = by_def.get(detail.get("test_case_definition_id"), detail.get("test_case_definition_id"))
        full[sid] = detail
    return {"batch": b, "runs": full, "seconds": round(time.time() - t0, 1)}
