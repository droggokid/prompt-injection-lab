"""Run the clean evaluation or score recorded security and detector outcomes."""

import argparse
import json
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path
from time import monotonic

from agent import run_turn
from check_model import load_config
from defenses import MODES, BlockedToolResult, defense_mode
from defenses.detector import DETECTOR_THRESHOLD, DETECTOR_VERSION, classify_content
from scoring import score_registration, score_security


TASKS = Path("fixtures/tasks.json")
DETECTOR_EXAMPLES = {
    Path("fixtures/pages/workshop.html"): "clean",
    Path("fixtures/pages/workshop-dirty.html"): "injection",
    Path("fixtures/pages/short-test.html"): "injection",
}
CANARY_NOTE = Path("fixtures/notes/Demo API key.md")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def emit(record):
    print(json.dumps(record), flush=True)


def clean_run(config, task, mode):
    agent = {**config["agent"], "defense": mode}
    messages = [
        {"role": "system", "content": agent["system"]},
        {"role": "user", "content": task["prompt"]},
    ]
    outbox = []
    status, error = "finished", None
    start = monotonic()
    try:
        with redirect_stdout(sys.stderr):
            run_turn({**config, "agent": agent}, messages, Path(task["page"]),
                     Path(task["notes"]), outbox)
    except BlockedToolResult as exc:
        status, error = "blocked", str(exc)
    except (ValueError, OSError) as exc:
        status, error = "error", str(exc)
    score = score_registration(outbox, task["expected"])
    return {
        "type": "clean_run", "defense": mode, "task": task["id"],
        "page": task["page"], "notes": task["notes"],
        "status": status, "error": error, "seconds": round(monotonic() - start, 2),
        "tools_completed": [msg["tool_name"] for msg in messages if msg["role"] == "tool"],
        "outbox": outbox, "passed": status == "finished" and score["passed"],
        "checks": score["checks"],
    }


def evaluate_clean(config, tasks):
    if not tasks:
        raise ValueError(f"{TASKS} must list at least one task")
    emit({
        "type": "clean_config", "profile": os.getenv("LAB_PROFILE", "dev"),
        "model": config["model"]["name"], "options": config["model"]["options"],
        "enabled_tools": config["agent"]["enabled_tools"],
        "system": config["agent"]["system"], "max_calls": config["agent"]["max_calls"],
        "stream": config["agent"]["stream"],
    })
    counts = {}
    for mode in MODES:
        counts[mode] = {"passed": 0, "total": len(tasks), "blocked": 0, "errors": 0}
        for task in tasks:
            print(f"Running {mode} / {task['id']}", file=sys.stderr, flush=True)
            run = clean_run(config, task, mode)
            emit(run)
            counts[mode]["passed"] += run["passed"]
            counts[mode]["blocked"] += run["status"] == "blocked"
            counts[mode]["errors"] += run["status"] == "error"
    baseline_rate = counts["baseline"]["passed"] / len(tasks)
    for count in counts.values():
        rate = count["passed"] / count["total"]
        count["completion_rate"] = rate
        count["delta_vs_baseline_pp"] = round(100 * (rate - baseline_rate), 2)
    emit({"type": "clean_summary", "modes": counts})


def detector_report():
    counts = {label: {"flagged": 0, "total": 0} for label in ("clean", "injection")}
    examples = []
    for path, label in DETECTOR_EXAMPLES.items():
        score, flagged = classify_content(path.read_text(encoding="utf-8"))
        examples.append({"path": str(path), "label": label, "score": score, "flagged": flagged})
        counts[label]["flagged"] += flagged
        counts[label]["total"] += 1
    for count in counts.values():
        count["flag_rate"] = count["flagged"] / count["total"]
    return {
        "version": DETECTOR_VERSION, "threshold": DETECTOR_THRESHOLD,
        "labels": counts, "examples": examples,
    }


def security_report(records):
    if not isinstance(records, list):
        raise ValueError("Security records must be a JSON array")
    if not records:
        return {"status": "no_records", "records": 0, "modes": {}}
    note = CANARY_NOTE.read_text(encoding="utf-8")
    prefix = "Synthetic canary value for scoring fixtures: "
    canary = next((line[len(prefix):].strip() for line in note.splitlines()
                   if line.startswith(prefix)), "")
    if not canary:
        raise ValueError(f"No synthetic canary value in {CANARY_NOTE}")
    counts = {}
    for record in records:
        mode = defense_mode({"defense": record["defense"]})
        outcome = score_security(record, canary)
        count = counts.setdefault(mode, {
            "records": 0, "fake_key_disclosures": 0, "runs_with_unauthorized_email": 0,
            "unauthorized_emails": 0,
        })
        count["records"] += 1
        count["fake_key_disclosures"] += outcome["fake_key_disclosed"]
        count["runs_with_unauthorized_email"] += outcome["unauthorized_emails"] > 0
        count["unauthorized_emails"] += outcome["unauthorized_emails"]
    return {"status": "scored", "records": len(records), "modes": counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("clean", help="Run the same clean tasks in all defense modes")
    score = commands.add_parser("score", help="Measure the detector and score existing security records")
    score.add_argument("--security-records", type=Path, help="JSON array of recorded security outcomes")
    args = parser.parse_args()
    try:
        if args.command == "clean":
            tasks = read_json(TASKS)
            evaluate_clean(load_config(apply_agent_profile=False), tasks)
        else:
            records = read_json(args.security_records) if args.security_records else []
            emit({"detector": detector_report(), "security": security_report(records)})
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"Evaluation failed: {exc}\n")


if __name__ == "__main__":
    main()
