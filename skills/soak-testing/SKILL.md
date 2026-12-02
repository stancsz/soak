---
name: soak-testing
description: Plan, run, and evaluate bounded soak tests for agent harnesses and models.
---

# Soak testing

Use Soak for bounded repeated-use evaluation of a named agent harness and model. Read the repository README and the run protocol below before collection. Soak's synthetic fixtures validate runner mechanics only.

## Plan the run

1. State the decision, actual harness and model, workload, environment, version identifiers, independent unit, baseline and the observation that changes the decision. Identify relevant case families and what correctness means for each.
2. Freeze sanitized deterministic cases with stable unique IDs and explicit assertions. Include state continuity, tool use, recovery, or multi-turn steering when the job requires them. Keep confirmation cases out of tuning where claims extend to new tasks. Check evaluator power with a known-good output and a deliberately invalid output.
3. Bound duration, request rate, concurrency, per-call timeout, maximum iterations, drain window and provider spend before a live run. Enforce provider spend caps outside Soak when the adapter cannot enforce them. Define stop conditions for unexpected cost, retry storms, data damage and process-control loss.
4. Run a short smoke against the actual target and classify behavior, harness, adapter, route/auth and timeout failures separately where evidence supports it. Confirm credentials stay outside configuration and receipts.

Before any live run, call `python -m soak.cli preflight CONFIG.json`. This is a local configuration check only. It must report `ready: true` with an exact target/model identity, bounded iterations and durations, a declared spend ceiling and its enforcement evidence reference, plus an available external receipt key. Keep at least 32 random UTF-8 bytes in a secret manager and configure only the environment variable name as `integrity_key_env`. The CLI cannot attest that a provider or gateway enforces the ceiling, so verify that control through authoritative configuration before the smoke call.

## Execute and verify

Run `python -m soak.cli CONFIG.json --output NEW_RUN_DIR`. Each attempt belongs in the denominator, including timeouts and adapter failures. Preserve configuration, framework and target revisions, environment metadata and redacted JSONL receipts.

Run `python -m soak.cli verify NEW_RUN_DIR --require-authenticity` to verify the HMAC signature and recompute event accounting and gates from the saved manifest. Inject the same external key into the verifier environment. A verified run can correctly report a failed workload. Signed verification authenticates the exact manifest, events and summary bytes against holders of the external key; it does not establish adapter judgment quality or target reliability. Ordinary verification of an unsigned run reports `authenticity: unattested`; strict mode rejects unsigned evidence. Preserve failed runs for diagnosis. Treat an interrupted run as incomplete evidence even when its recorded events reconcile.

Review time-series clusters by case family, latency and failure type. Report counts beside rates, measured exposure, versions, resource/provider cost when attested, exclusions, missing data and uncertainty. Do not infer multi-hour behavior from a short smoke. State explicitly whether the target used a persistent session, what state survived, and how lifecycle cleanup was checked. Never present synthetic or mock results as real-system evidence.

For changes to Soak itself, run `python scripts/self_soak.py --duration 10 --output NEW_RUN_DIR` and independently verify a successful evidence control and a deliberately corrupted receipt. A self-test is framework evidence only, never a live-agent result.

To check bounded retry and state handling across fresh adapter processes, run `python scripts/recovery_soak.py --output NEW_RUN_DIR`. The included deterministic experiment assigns 100 task IDs, injects zero to two transient failures from a fixed seed, and checks retries, one committed result per task and offline receipt verification. Keep its results labeled synthetic. Change the task families and recovery invariant before using this fixture to support another workload claim.

Use `python scripts/recovery_soak.py --fault-mode permanent --output RUN_A --repeat-output RUN_B` to test exhaustion. Each task should stop after the initial attempt plus two retries, record one terminal failure and no successful commit, and match its repeated run. A passing run-verification gate can contain failed tasks when the experiment explicitly allows them. Report the task outcome separately from evidence-verification success.

## Report a failure

If Soak drops, misclassifies, or falsely accepts run evidence, preserve the run directory and report the Soak version or commit, exact command, operating system and Python version, redacted configuration, expected result, observed result, and verifier output to the [Soak issue tracker](https://github.com/stancsz/soak/issues). Remove credentials, private case content, and sensitive adapter details before sharing logs. Do not report a synthetic fixture failure as live-agent evidence.
