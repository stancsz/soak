"""Run a deterministic 100-task recovery soak across fresh adapter processes."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from soak.runner import run
from soak.verify import verify

SEED = 20261202
TASK_COUNT = 100
RETRY_LIMIT = 2


def adapter(state_path):
    case = json.load(sys.stdin)
    path = Path(state_path)
    if path.exists():
        state = json.loads(path.read_text(encoding="utf-8"))
    else:
        state = {"tasks": {}}

    task_id = case["id"]
    task = state["tasks"].setdefault(task_id, {
        "required_transient_failures": case["transient_failures"],
        "fault_mode": case.get("fault_mode", "transient"),
        "attempts": 0,
        "committed_results": 0,
        "terminal_failures": 0,
    })
    attempt_limit = (RETRY_LIMIT + 1 if task["fault_mode"] == "permanent"
                     else task["required_transient_failures"] + 1)
    while task["attempts"] < attempt_limit:
        task["attempts"] += 1
        path.write_text(json.dumps(state, sort_keys=True), encoding="utf-8")
        if (task["fault_mode"] == "transient" and
                task["attempts"] > task["required_transient_failures"]):
            task["committed_results"] += 1
            path.write_text(json.dumps(state, sort_keys=True), encoding="utf-8")
            break
    if task["fault_mode"] == "permanent" and task["terminal_failures"] == 0:
        task["terminal_failures"] = 1
        path.write_text(json.dumps(state, sort_keys=True), encoding="utf-8")

    passed = (task["fault_mode"] == "transient" and
              task["attempts"] <= RETRY_LIMIT + 1 and task["committed_results"] == 1)
    print(json.dumps({
        "passed": passed,
        "detail": json.dumps({"task_id": task_id, "attempts": task["attempts"]}),
    }))


def run_experiment(output, fault_mode="transient"):
    output = Path(output).resolve()
    state_path = output / "recovery-state.json"
    cases = [
        {"id": f"task-{index:03d}", "transient_failures": (SEED + index) % (RETRY_LIMIT + 1),
         "fault_mode": fault_mode}
        for index in range(TASK_COUNT)
    ]
    config = {
        "duration_seconds": 60,
        "timeout_seconds": 3,
        "max_runs": TASK_COUNT,
        "interval_seconds": 0,
        "command": [sys.executable, str(Path(__file__).resolve()), "--adapter", str(state_path)],
        "cases": cases,
        "gates": {"min_iterations": TASK_COUNT, "max_failure_rate": 1 if fault_mode == "permanent" else 0},
    }
    summary = run(config, output)
    verified = verify(output)
    events = [json.loads(line) for line in (output / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    state = json.loads(state_path.read_text(encoding="utf-8"))
    expected_ids = {case["id"] for case in cases}
    actual_ids = set(state["tasks"])
    correct_attempts = all(state["tasks"][case["id"]]["attempts"] == (
        RETRY_LIMIT + 1 if fault_mode == "permanent" else case["transient_failures"] + 1
    ) for case in cases if case["id"] in actual_ids)
    exactly_once = all(task["committed_results"] == (fault_mode == "transient") and
                        task["terminal_failures"] == (fault_mode == "permanent")
                        for task in state["tasks"].values())
    passed = (
        summary["iterations"] == TASK_COUNT
        and summary["failures"] == (TASK_COUNT if fault_mode == "permanent" else 0)
        and verified["verified"]
        and actual_ids == expected_ids
        and correct_attempts
        and exactly_once
        and len(events) == TASK_COUNT
    )
    report = {
        "experiment": "deterministic-fresh-process-recovery",
        "seed": SEED,
        "tasks_assigned": TASK_COUNT,
        "tasks_recorded": len(actual_ids),
        "retry_limit": RETRY_LIMIT,
        "fault_mode": fault_mode,
        "iterations": summary["iterations"],
        "failed_iterations": summary["failures"],
        "run_verified": verified["verified"],
        "verified_run": verified["verified"],
        "unique_task_state": actual_ids == expected_ids,
        "expected_attempt_counts": correct_attempts,
        "one_terminal_result_per_task": exactly_once,
        "experiment_outcome": "pass" if passed else "fail",
        "acceptance_gates_outcome": summary["outcome"],
        "scope": "Local synthetic retry and shared-state accounting only.",
    }
    (output / "recovery-experiment.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return report


def compare_runs(first, second):
    def read_run(path):
        root = Path(path)
        events = [json.loads(line) for line in (root / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        state = json.loads((root / "recovery-state.json").read_text(encoding="utf-8"))
        outcomes = [{key: event[key] for key in ("iteration", "case_id", "status", "detail")} for event in events]
        return outcomes, state

    first_events, first_state = read_run(first)
    second_events, second_state = read_run(second)
    equivalent = first_events == second_events and first_state == second_state
    result = {"repeat_runs_equivalent": equivalent, "tasks_compared": len(first_events),
              "outcome": "pass" if equivalent and len(first_events) == TASK_COUNT else "fail"}
    (Path(first) / "repeat-comparison.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    return 0 if result["outcome"] == "pass" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", help="New directory for run evidence")
    parser.add_argument("--fault-mode", choices=("transient", "permanent"), default="transient")
    parser.add_argument("--repeat-output", help="Second new directory for deterministic repeat comparison")
    parser.add_argument("--adapter", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.adapter:
        adapter(args.adapter)
        return 0
    if not args.output:
        parser.error("--output is required")
    result = run_experiment(args.output, args.fault_mode)
    if result["experiment_outcome"] != "pass":
        return 1
    if args.fault_mode == "permanent":
        if not args.repeat_output:
            parser.error("permanent mode requires --repeat-output")
        repeated = run_experiment(args.repeat_output, args.fault_mode)
        if repeated["experiment_outcome"] != "pass":
            return 1
        return compare_runs(args.output, args.repeat_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
