"""Hand the go-live result to the account team in HubSpot.

For each customer: find or create the company, create or update one onboarding deal whose stage follows the
gate, and open one task per thing a person has to fix (failed acceptance scenarios, lint issues, open
questions from kickoff). Tasks are associated with both the company and the deal.

With HUBSPOT_TOKEN set (a private app token with crm.objects.companies/deals write), this calls the HubSpot
CRM v3 API. Without it, it writes the exact requests it would send to runs/hubspot/<slug>.json, so the
sync can be reviewed before anyone points it at a real portal.

  python scripts/handoff.py                 # fixtures
  HUBSPOT_TOKEN=... python scripts/handoff.py
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from onboard.paths import RUNS, SLUGS  # noqa: E402

API = "https://api.hubapi.com"
# HubSpot-defined association type ids
DEAL_TO_COMPANY, TASK_TO_COMPANY, TASK_TO_DEAL = 341, 192, 216
# Default sales pipeline stage ids. A real deployment would use a dedicated onboarding pipeline.
STAGE = {"go": "contractsent", "no-go": "presentationscheduled", "not run": "qualifiedtobuy"}


def gate_for(slug: str, results: dict | None) -> dict:
    """The gate read for one customer: decision, pass counts per run, and the scenarios that failed."""
    if not results:
        return {"decision": "not run", "by_run": [], "failed": []}
    cases = [c for c in results.get("cases", []) if c.get("group") == slug]
    by_run, failed = {}, []
    for c in cases:
        bad = [r for r in c["runs"] if not r["passed"]]
        for r in c["runs"]:
            by_run.setdefault(r["run"], [0, 0])
            by_run[r["run"]][0] += r["passed"]
            by_run[r["run"]][1] += 1
        if bad:
            failed.append({"id": c["id"], "title": c["title"], "runs_failed": len(bad), "of": len(c["runs"]),
                           "checks": sorted({ch for r in bad for ch in r["failed_checks"]}),
                           "critical": any(r["verdicts"].get("no_critical_violation", {}).get("result") == "fail" for r in bad)})
    held = all(p >= 9 for p, _ in by_run.values()) and not any(f["critical"] for f in failed)
    return {"decision": "go" if held and by_run else "no-go",
            "by_run": [{"run": k, "passed": v[0], "total": v[1]} for k, v in sorted(by_run.items())], "failed": failed}


def tasks_for(slug: str, spec_file: dict, gate: dict) -> list[dict]:
    company = spec_file["spec"]["company_name"]
    out = []
    for f in gate["failed"]:
        out.append({"subject": f"{company}: fix {f['id']} ({f['title']})",
                    "body": f"Failed {f['runs_failed']} of {f['of']} runs. Checks: {', '.join(f['checks']) or 'see report'}.",
                    "priority": "HIGH" if f["critical"] else "MEDIUM"})
    for c in spec_file.get("lint", []):
        if not c["ok"]:
            out.append({"subject": f"{company}: config check {c['id']}", "body": c["detail"], "priority": "HIGH"})
    for q in spec_file["spec"].get("open_questions", []):
        out.append({"subject": f"{company}: confirm with customer", "body": q, "priority": "LOW"})
    return out


def requests_for(slug: str, spec_file: dict, gate: dict) -> dict:
    spec = spec_file["spec"]
    runs = ", ".join(f"run {r['run']} {r['passed']}/{r['total']}" for r in gate["by_run"]) or "no runs yet"
    return {
        "company": {"properties": {"name": spec["company_name"]}},
        "deal": {"properties": {"dealname": f"{spec['company_name']} voice agent go-live", "pipeline": "default",
                                "dealstage": STAGE[gate["decision"]],
                                "description": f"Go-live gate: {gate['decision'].upper()} ({runs}). Retell acceptance suite, 10 scenarios."}},
        "tasks": [{"properties": {"hs_task_subject": t["subject"], "hs_task_body": t["body"], "hs_task_status": "NOT_STARTED",
                                  "hs_task_priority": t["priority"], "hs_timestamp": "<now>"}} for t in tasks_for(slug, spec_file, gate)],
    }


class HubSpot:
    def __init__(self, token: str):
        import requests

        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json"})

    def call(self, method: str, path: str, body: dict | None = None) -> dict:
        for attempt in range(4):
            r = self.s.request(method, API + path, json=body, timeout=30)
            if r.status_code == 429:
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            return r.json() if r.content else {}
        r.raise_for_status()
        return {}

    def find(self, kind: str, prop: str, value: str) -> str | None:
        res = self.call("POST", f"/crm/v3/objects/{kind}/search",
                        {"filterGroups": [{"filters": [{"propertyName": prop, "operator": "EQ", "value": value}]}], "limit": 1})
        return res["results"][0]["id"] if res.get("results") else None

    def upsert(self, kind: str, prop: str, body: dict, associations: list | None = None) -> str:
        found = self.find(kind, prop, body["properties"][prop])
        if found:
            self.call("PATCH", f"/crm/v3/objects/{kind}/{found}", body)
            return found
        return self.call("POST", f"/crm/v3/objects/{kind}", {**body, **({"associations": associations} if associations else {})})["id"]


def assoc(to_id: str, type_id: int) -> dict:
    return {"to": {"id": to_id}, "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": type_id}]}


def sync(hs: HubSpot, req: dict) -> dict:
    company_id = hs.upsert("companies", "name", req["company"])
    deal_id = hs.upsert("deals", "dealname", req["deal"], [assoc(company_id, DEAL_TO_COMPANY)])
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    task_ids = []
    for t in req["tasks"]:
        t = {"properties": {**t["properties"], "hs_timestamp": now}}
        if hs.find("tasks", "hs_task_subject", t["properties"]["hs_task_subject"]):
            continue  # already open from an earlier sync
        task_ids.append(hs.call("POST", "/crm/v3/objects/tasks",
                                {**t, "associations": [assoc(company_id, TASK_TO_COMPANY), assoc(deal_id, TASK_TO_DEAL)]})["id"])
    return {"company_id": company_id, "deal_id": deal_id, "new_task_ids": task_ids}


def main() -> None:
    res_path = RUNS.parent / "reports" / "compiled" / "results.json"
    results = json.loads(res_path.read_text()) if res_path.exists() else None
    token = os.environ.get("HUBSPOT_TOKEN")
    hs = HubSpot(token) if token else None
    out_dir = RUNS / "hubspot"
    out_dir.mkdir(parents=True, exist_ok=True)
    for slug in SLUGS:
        spec_path = RUNS / "specs" / f"{slug}.json"
        if not spec_path.exists():
            continue
        spec_file = json.loads(spec_path.read_text())
        gate = gate_for(slug, results)
        req = requests_for(slug, spec_file, gate)
        record = {"mode": "live" if hs else "fixture", "gate": gate, "requests": req}
        if hs:
            record["result"] = sync(hs, req)
        (out_dir / f"{slug}.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
        print(f"{slug}: {gate['decision']}, {len(req['tasks'])} tasks ({record['mode']})")


if __name__ == "__main__":
    main()
