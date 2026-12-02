# Plan: independently verifiable Soak run evidence

**Decision:** Should Soak prioritize run evidence verification before concurrency or persistent-session orchestration?

**Plan revision:** `b5d54207c4f8aff7cd9a6db1f22076a860075ca5` baseline. Advisor approved the bounded evidence and offline-verifier increment on 2026-12-01. Receipt `5148f0a6a2dc464283deb35862f548e6`.

## Task and research question

An agent asks Codex to run a fixed sanitized workload against an agent harness and decide whether correctness, exposure and latency gates held. Research question: does an offline verifier catch incomplete or contradictory run evidence while retaining a correct failure result for the workload?

## Baseline and prediction

Baseline is the current local runner with JSONL events and a summary, without a normal CLI verification path. Prediction: an independent replay of the manifest and events will accept a complete positive control and reject a run whose event is removed or whose summary is altered. The independent oracle recomputes assignments, counts, failure rate, nearest-rank p95 and gate violations from saved inputs and events.

## Candidate, budget and controls

Candidate adds a `verify RUN_DIR` CLI path, preserves the existing run invocation, hashes the public run settings and framework implementation, and excludes adapter command arguments from the saved manifest. Configuration and cases are local fixtures. No model, provider or shared service is called. Fixed local budget: full standard-library test suite plus one four-iteration synthetic CLI run and its positive and corrupted-receipt verification controls. All results are exploratory engineering checks, not a live reliability study.

Positive control: run `examples/synthetic.json`, then verify all four events. Negative control: remove one event from a copy and require verification to reject it. Any false acceptance is a stop condition and blocks acceptance of the verifier.

## Decision rule

Accept this increment only if the complete regression suite passes, the four-event control verifies with independently matching counts and gates, the corrupted receipt fails verification, the Northstar contract checker passes, and the documented CLI works. A failure triggers repair and rerun of affected checks. Passing establishes only local evidence-accounting behavior. It cannot justify model reliability, endurance, economics or market adoption.

## Confirmation and follow-up

This fixed-fixture test does not test generalization to new case families. Before a live study, freeze a named harness and model version, workload families, evaluator and held-out cases, exposure and spend bounds, existing-smoke comparator, provider-attested cost and resource evidence, restart/recovery conditions, and independent scoring procedure. Compare matched tasks and budgets. Preserve all failures and retries in the denominator. Promote the product direction only if the study shows decision-relevant failures or drift that the baseline misses while the verifier controls remain sound.

## Advisor decision

Verdict: approved. Advisor directed the bounded v2 evidence and offline verifier, fixed local exposure, matched manual or existing-runner baseline, zero provider calls, independent controls and exact-candidate QA. Risk recorded: fixture-only success is not live reliability. The baseline comparison and five-peer research belong to the follow-up direction decision, not a claim in this local implementation test.

## Follow-up experiment: repeated recovery through fresh adapters

**Advisor plan receipt:** `f24849db44a74d74a36d0229a1fed1bb`, 2026-12-02.

Run exactly 100 local synthetic tasks through the normal Soak runner. Every adapter process is fresh. A deterministic seeded fixture injects zero, one, or two transient tool failures per task. The adapter retries within a fixed cap and persists task-attempt and completion state in the run directory. No model or provider is called.

Primary acceptance: all 100 assigned tasks pass, each task has exactly its prescribed attempt count and one committed result, state contains no unknown or duplicate task IDs, and the saved run passes offline verification. Any lost, duplicated or cross-contaminated task fails the experiment. Preserve task outcomes, attempt counts and configuration with the run.

This tests deterministic retry and shared-state accounting across fresh local processes. It does not test a real agent's reasoning, actual tool/server failure behavior, multi-hour drift, or provider billing. A later real-harness study requires its own target, workload, evaluator, duration, rate and spend authorization.

## Follow-up experiment: deterministic retry exhaustion

**Advisor plan receipt:** `03f25ab22dd040afb74a4e29cef934cc`, 2026-12-02.

Run two 100-task local synthetic soaks with a permanent tool fault. Each task must exhaust exactly three attempts (one initial attempt plus two retries), record exactly one terminal failure and no successful commit, and produce the same task-level outcomes and state in the repeat run. The Soak run itself should verify successfully with a declared 100% failure-rate allowance, separating valid evidence collection from workload success. Any retry beyond the cap, early termination, duplicate terminal result or run-to-run divergence fails the experiment. No model or provider call is allowed.

**Observed result:** `python scripts/recovery_soak.py --fault-mode permanent --output %TEMP%/soak-permanent-a --repeat-output %TEMP%/soak-permanent-b` passed both 100-task runs. Each had 100 failed task iterations, a verified evidence run, the expected three attempts per task, one terminal failure per task, and no successful commits. The repeat comparison matched all 100 event outcomes and complete task state. Raw logs and receipts are preserved in `docs/evidence/recovery-exhaustion-2026-12-02/`. This establishes deterministic synthetic retry-exhaustion accounting only.

## Live-target preflight gate

Advisor direction: keep work local until the target model identity and enforceable spend cap are known. Add a provider-free preflight that rejects missing identity/cap and accepts an explicitly identified, bounded config. The local CLI reports its spend-cap evidence as operator-declared and unverified.

Acceptance: the selected `examples/clinic-real-soak.json` config fails preflight with missing identity and spend cap; a synthetic complete config passes with zero provider calls; invalid/incomplete config returns exit 2. Passing this check is not authorization to call the provider or proof the configured cap is enforced.

## Adversarial receipt controls

**Advisor decision receipt:** `resp_02f3604de9a39773016b0f8355e4f087d08e94be149c020aa2` (`gpt-6-luna`, high effort; 2026-12-02). Advisor selected offline adversarial controls before any live study because anti-gaming remained unknown and no authorized live target was available.

Prediction: a valid failed-workload receipt and a valid permanent-fault receipt verify while missing events, fabricated sequence/assignment data, forged failure denominators, unearned gate passes, and impossible early duration termination are rejected. Budget: local standard-library tests and existing synthetic fault evidence only; zero provider calls. A false acceptance blocks any local anti-gaming claim.

### Observed result

`python scripts/recovery_soak.py --output %TEMP%/soak-recovery-100` completed 100/100 tasks with 0 failed iterations. The seed was 20261202. All 100 unique task IDs appeared in event receipts and state, each recorded its required 1–3 attempts, and each had exactly one committed result. `python -m soak.cli verify %TEMP%/soak-recovery-100` verified the run. Raw outputs are preserved in `docs/evidence/recovery-soak-2026-12-02/`. This supports only deterministic local retry/state accounting. The full suite first had one drain-timeout failure immediately after the 100-process run. The focused runner suite and the full 43-test suite both passed on immediate unloaded rerun.

## External-key authenticity extension

**Advisor route receipt:** `resp_0234e304a0faf4e4016b0f8d05476887d0babc0d436d58ee69` chose scoped HMAC signing with an external secret and strict verification because consistency-only checks cannot reject coordinated edits. Follow-up receipt `resp_084255b3c9001a1d016b0f8d3cf43487d0f0bce62c0d23085` accepted the scoped HMAC plan. Acceptance controls: positive authenticated run verifies; edits to the manifest, event log, summary or signature fail; configured signed runs cannot downgrade by deleting the signature; strict verification rejects unsigned runs; short or missing keys fail before output creation; and no key material appears in run artifacts. Live preflight must make zero provider calls while rejecting unavailable keys. These tests authenticate exact artifact bytes against the key holder but do not establish adapter semantic quality or provider cap enforcement.
