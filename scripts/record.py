"""Live run: Claude writes each customer's spec, code compiles and lints it, Retell runs the acceptance suite.

Needs ANTHROPIC_API_KEY and RETELL_API_KEY. Writes everything under runs/ so CI can grade it offline.

  python scripts/record.py --runs 3 --template-runs 1
  python scripts/record.py --specs-only          # Claude + guard + compile + lint, no Retell
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from onboard import extract, guard, judge, retell_ops  # noqa: E402
from onboard.compile import compile_spec, compile_template  # noqa: E402
from onboard.lint import lint  # noqa: E402
from onboard.paths import RUNS, SLUGS  # noqa: E402
from onboard.suite import scenarios, tools_from_notes  # noqa: E402
from onboard.transcript import summarize  # noqa: E402


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build_configs(slug: str) -> dict:
    notes = extract.notes(slug)
    spec, usage = extract.propose(slug)
    problems = guard.check(spec, notes)
    compiled = compile_spec(slug, spec)
    template = compile_template(slug, notes, tools_from_notes(notes), spec["company_name"])
    checks = lint(slug, spec, compiled)
    write(RUNS / "specs" / f"{slug}.json", {"spec": spec, "usage": usage, "guard_problems": problems, "lint": checks})
    write(RUNS / "config" / f"{slug}.compiled.json", compiled)
    write(RUNS / "config" / f"{slug}.template.json", template)
    bad = [c for c in checks if not c["ok"]]
    print(f"{slug}: spec ${usage['cost_usd']:.3f} {usage['latency_s']}s, {len(usage.get('repairs', []))} repairs, guard {len(problems)} problems, lint {len(checks) - len(bad)}/{len(checks)}")
    for p in problems + [f"lint {c['id']}: {c['detail']}" for c in bad]:
        print("   ", p)
    return {"compiled": compiled, "template": template, "spec": spec}


def run_setup(c, slug: str, setup: str, config: dict, voice: str, n: int, log: dict, spec: dict) -> None:
    ids = retell_ops.provision(c, slug, config, voice)
    suite = scenarios(slug)
    case_ids = retell_ops.load_suite(c, ids["llm_id"], suite, setup, spec)
    log.setdefault(slug, {})[setup] = {**ids, "test_case_definition_ids": case_ids, "batches": []}
    rules = {s["id"]: s.get("critical") for s in suite}
    for k in range(1, n + 1):
        res = retell_ops.run_batch(c, ids["llm_id"], case_ids)
        write(RUNS / "raw" / setup / f"{slug}_run{k}.json", res)
        b = res["batch"]
        log[slug][setup]["batches"].append({"id": b["test_case_batch_job_id"], "status": b["status"], "pass": b.get("pass_count"),
                                            "fail": b.get("fail_count"), "error": b.get("error_count"), "seconds": res["seconds"]})
        lines = []
        for s in suite:
            run = res["runs"].get(s["id"], {"status": "missing"})
            summ = summarize(run, config["routes"])
            verdict = judge.judge(rules[s["id"]], summ["text"]) if rules[s["id"]] and summ["text"].strip() else None
            lines.append({"id": s["id"], "slug": slug, "run": k, "summary": summ, "judge": verdict})
        path = RUNS / setup / f"run{k}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            for line in lines:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")
        print(f"{slug} {setup} run {k}: retell {b.get('pass_count')}/{b.get('total_count')} in {res['seconds']}s")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--template-runs", type=int, default=1)
    ap.add_argument("--specs-only", action="store_true")
    ap.add_argument("--only", nargs="*", default=SLUGS)
    a = ap.parse_args()
    configs = {slug: build_configs(slug) for slug in a.only}
    if a.specs_only:
        return
    for setup in ("compiled", "template"):
        for f in (RUNS / setup).glob("run*.jsonl"):
            f.unlink()
    c = retell_ops.client()
    voice = retell_ops.pick_voice(c)
    log: dict = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "voice_id": voice, "sim_user_model": retell_ops.SIM_USER_MODEL}
    for slug in a.only:
        run_setup(c, slug, "compiled", configs[slug]["compiled"], voice, a.runs, log, configs[slug]["spec"])
        if a.template_runs:
            run_setup(c, slug, "template", configs[slug]["template"], voice, a.template_runs, log, configs[slug]["spec"])
        write(RUNS / "retell_log.json", log)


if __name__ == "__main__":
    main()
