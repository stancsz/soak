"""Independently reconcile a completed Soak run from its local receipts."""
import hashlib
import json
import math
from pathlib import Path
from .integrity import verify_signature


def verify(run_dir, *, require_authenticity=False):
    root = Path(run_dir)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    authenticated = verify_signature(root, manifest, required=require_authenticity)
    summary = json.loads((root / "summary.json").read_text(encoding="utf-8"))
    config = manifest.get("config")
    if manifest.get("schema_version") != 2 or not isinstance(config, dict):
        raise ValueError("run has no independently verifiable configuration")
    duration = config.get("duration_seconds")
    if (isinstance(duration, bool) or not isinstance(duration, (int, float)) or
            not math.isfinite(duration) or duration <= 0):
        raise ValueError("invalid configured duration")
    identity = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
    if identity != manifest.get("config_sha256"):
        raise ValueError("configuration hash mismatch")
    cases = config.get("cases")
    if (not isinstance(cases, list) or not cases or
            manifest.get("case_ids") != [case.get("id") for case in cases]):
        raise ValueError("manifest case IDs do not match the saved configuration")
    implementation = hashlib.sha256()
    for source in sorted(Path(__file__).parent.glob("*.py")):
        implementation.update(source.name.encode())
        implementation.update(source.read_bytes())
    if implementation.hexdigest() != manifest.get("implementation_sha256"):
        raise ValueError("framework implementation hash mismatch")
    events = [json.loads(line) for line in (root / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    max_runs = config.get("max_runs", 0)
    termination = summary.get("termination")
    if termination not in {"duration", "max_runs", "interrupted"}:
        raise ValueError("unknown run termination")
    if termination == "max_runs" and (not max_runs or len(events) != max_runs):
        raise ValueError("event count does not match max_runs termination")
    if termination == "duration" and max_runs and len(events) >= max_runs:
        raise ValueError("duration termination conflicts with max_runs completion")
    if termination == "interrupted" and not summary.get("gate_violations"):
        raise ValueError("interrupted run must fail an acceptance gate")
    for index, event in enumerate(events, 1):
        if event.get("iteration") != index or event.get("case_id") != cases[(index - 1) % len(cases)]["id"]:
            raise ValueError("event sequence or assigned case mismatch")
        if event.get("status") not in {"pass", "fail", "error", "timeout"}:
            raise ValueError("unknown event status")
        elapsed = event.get("elapsed_seconds")
        if isinstance(elapsed, bool) or not isinstance(elapsed, (int, float)) or not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("invalid event latency")
    failures = sum(event["status"] != "pass" for event in events)
    latencies = sorted(event["elapsed_seconds"] for event in events)
    p95 = latencies[max(0, math.ceil(len(latencies) * .95) - 1)] if latencies else None
    elapsed = summary.get("elapsed_seconds")
    if isinstance(elapsed, bool) or not isinstance(elapsed, (int, float)) or not math.isfinite(elapsed) or elapsed < 0:
        raise ValueError("invalid summary elapsed time")
    if termination == "duration" and elapsed + 0.00005 < duration:
        raise ValueError("duration termination occurred before the configured duration")
    rate = failures / len(events) if events else 1
    gates = config.get("gates", {})
    expected = []
    if termination == "interrupted":
        expected.append("interrupted")
    if len(events) < gates.get("min_iterations", 1):
        expected.append("min_iterations")
    if elapsed < gates.get("min_elapsed_seconds", 0):
        expected.append("min_elapsed_seconds")
    if rate > gates.get("max_failure_rate", 0):
        expected.append("max_failure_rate")
    if "max_p95_seconds" in gates and (p95 is None or p95 > gates["max_p95_seconds"]):
        expected.append("max_p95_seconds")
    if (summary.get("iterations"), summary.get("failures"), summary.get("failure_rate"),
            summary.get("p95_seconds"), summary.get("gate_violations"),
            summary.get("outcome")) != (len(events), failures, rate, p95, expected,
                                         "pass" if events and not expected else "fail"):
        raise ValueError("summary does not reconcile with event evidence and gates")
    return {"verified": True, "iterations": len(events), "failures": failures,
            "workload_outcome": summary["outcome"], "gate_violations": expected,
            "authenticity": "authenticated" if authenticated else "unattested"}
