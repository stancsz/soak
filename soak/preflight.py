"""Validate declared safeguards for a live soak without contacting its target."""
import json
import math
from pathlib import Path
from .integrity import read_key


def preflight(config_path):
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    errors = []
    target = config.get("live_target")
    if not isinstance(target, dict):
        errors.append("live_target_missing")
    else:
        for field in ("provider", "harness", "model_id", "model_revision"):
            value = target.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append("live_target_" + field + "_missing")

    spend = config.get("provider_spend_cap_usd")
    if isinstance(spend, bool) or not isinstance(spend, (int, float)) or not math.isfinite(spend) or spend <= 0:
        errors.append("provider_spend_cap_missing_or_invalid")
    if config.get("spend_cap_enforcement") not in {"provider", "gateway"}:
        errors.append("spend_cap_enforcement_missing")
    evidence = config.get("spend_cap_evidence")
    if not isinstance(evidence, str) or not evidence.strip():
        errors.append("spend_cap_evidence_missing")

    try:
        read_key(config.get("integrity_key_env"))
    except ValueError:
        errors.append("integrity_key_missing_or_invalid")

    max_runs = config.get("max_runs")
    if isinstance(max_runs, bool) or not isinstance(max_runs, int) or max_runs <= 0:
        errors.append("max_runs_missing_or_invalid")
    for field in ("duration_seconds", "timeout_seconds"):
        value = config.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            errors.append(field + "_missing_or_invalid")

    return {
        "ready": not errors,
        "errors": errors,
        "provider_calls": 0,
        "spend_cap_attestation": "operator_declared_unverified",
    }
