# Soak evidence-verifier increment acceptance

## Scope and candidate

Scope is a local implementation increment for a Northstar draft, Soak CLI evidence verification, operating skill and supporting plan/research. This is not a product release review or a live reliability study. The current candidate and earlier local checks are tracked in the final acceptance section below. Their evidence does not establish a live reliability study or external authenticity.

## Observed checks

| Check | Command or procedure | Result |
|---|---|---|
| Full repository regression | `python -m unittest discover -s tests -v` | 43 tests passed in 7.968 seconds after termination-validation changes. |
| Positive CLI run | `python -m soak.cli examples/synthetic.json --output %TEMP%/soak-last` | Four fixture iterations, zero failures, outcome pass, termination max_runs. |
| Offline receipt check | `python -m soak.cli verify %TEMP%/soak-last` | Verified four events, zero failures, no gate violations. |
| Corrupted receipt control | `test_verifier_recomputes_summary_and_rejects_dropped_event` | Passed. The test truncates the event file and edits the summary to match. Verification rejects the event count that conflicts with max_runs. |
| Secret-argument omission | Same verifier regression | Passed. Manifest config excludes the adapter command. |
| Reusable framework self-soak | `python scripts/self_soak.py --duration 10 --output %TEMP%/soak-self-confirm2` | Self-test passed. Forty injected iterations, eight per each of pass, fail, malformed, noisy and timeout. This is subprocess fault-injection evidence only. |
| Northstar structure | `python C:/Users/stanc/.agents/skills/northstar/scripts/contract.py check NORTHSTAR.md` | Valid contract structure, status draft. |
| Whitespace check | `git diff --check` | Passed. |

## Advisor disposition

Advisor reviewed this exact scoped evidence and ruled: **Ready as a local implementation increment, but not for final QA approval or release.** The recorded next action was to preserve this local-only disposition with open reviewer, live-study, three-approval and release gates. Advisor consultation receipt `85f56e7591be4be7a31db7c7e993a225`.

## Limits and open gates

- Independent nonauthor reviewer acceptance has not been obtained. This disposition is therefore an Advisor-reviewed implementation result, not independent QA approval.
- A local read-only `codex exec review --uncommitted --ignore-user-config --model gpt-6-luna -c model_reasoning_effort=high --ephemeral` attempt failed before review because the host account reports `gpt-6-luna` is outside its accessible model catalog. The configured workstation policy requires Luna, high effort, and no fallback. The earlier attempt with user config also encountered an unauthenticated Notion MCP server. No alternate model was used. Independent QA remains unverified.
- No live named harness or model was exercised. No provider cost, extended resource drift, persistence, restart recovery or endurance result is established.
- Five alternatives were compared from their first-party documentation in [the research comparison](../research/agent-soak-alternatives-2026-12-01.md). No alternatives were installed or run head to head.
- The verifier detects internal inconsistencies and event loss under fixed `max_runs`. It cannot detect a coordinated rewrite of the manifest, events and summary by an actor who can write the run directory.
- Northstar remains draft. Pivot and anti-gaming tests lack completed cross-interface and broad tamper evidence. Economic linkage, payer, costs and funding runway are unknown.
- Three independent Advisor approvals on the same frozen revision and local/remote release checks remain outstanding.

## Decision

Accept only the local evidence-verifier implementation increment. Keep the product direction and all claims about live reliability, endurance, adoption, economics and release open. Do not promote Northstar to active on this evidence.

## Follow-up recovery experiment, 2026-12-02

Advisor approved a 100-task deterministic fresh-process recovery soak under receipt `f24849db44a74d74a36d0229a1fed1bb`. `python scripts/recovery_soak.py --output %TEMP%/soak-recovery-100` completed all 100 tasks, zero failed iterations, unique task state, expected 1–3 attempts per task, one committed result per task and successful offline verification. Raw evidence is saved under [recovery soak evidence](evidence/recovery-soak-2026-12-02/). The experiment supports only synthetic retry and shared-state accounting.

The immediately following full test suite had one failure in `test_bounded_drain_finishes_inflight_iteration`, where the adapter timed out during process-heavy load. A separate focused runner suite then passed, followed by an unloaded full-suite rerun with 43/43 passing in 9.778 seconds. Record the first failure as a timing sensitivity under load, not as erased noise. No production code repair was needed. Long-run schedule isolation from other CPU-heavy checks remains an operational consideration.

This is Advisor-reviewed local QA, not independent nonauthor QA. The original broader goal remains open for actual harness evaluation, independent review, additional same-revision Advisor approvals and Northstar metric validation.

## Retry exhaustion repeatability, 2026-12-02

Advisor approved a local permanent-fault experiment under receipt `03f25ab22dd040afb74a4e29cef934cc`. Two 100-task runs each exhausted the initial attempt plus two retries, recorded 100 task failures and one terminal failure per task, produced no successful commits, and passed Soak's evidence verifier under an explicit 100% failure-rate allowance. The repeat comparison matched all 100 task-level event outcomes and all task state. Evidence is preserved under [retry-exhaustion evidence](evidence/recovery-exhaustion-2026-12-02/). This does not establish live agent recovery.

## Live target preflight

Added `python -m soak.cli preflight CONFIG.json` to reject live runs that omit explicit provider/harness/model identity, bounded request/time settings, or a declared provider/gateway spend cap and evidence reference. It performs no provider calls and marks spend-cap enforcement as operator-declared and unverified. The selected `examples/clinic-real-soak.json` returns `ready: false`, `provider_calls: 0`, and missing-target/cap errors. A complete synthetic configuration passes, also with zero calls. The full suite passes 46 tests after these additions. This protects the live-run decision but does not supply the missing target identity or cap evidence.

## Clean installation check, 2026-12-02

Built `soak_testing_framework` version `0.1.0` with `python -m pip wheel --no-deps --no-build-isolation --wheel-dir %TEMP%/soak-package-acceptance/wheelhouse .` and installed the wheel into a fresh local virtual environment without network access. Wheel SHA-256: `1367037cc500ba2b0d192b58df95275b16e171b3347be3f8cfff62d34c4c5cb6`.

The first outside-checkout attempt with the bundled relative adapter path failed all four fixture cases, and the offline verifier reconciled that failed run correctly. This exposed a README ambiguity. After configuring the adapter with an absolute path, the installed `soak.exe` command ran four cases successfully and `soak.exe verify` verified them from outside the repository. README now states the path requirement. The first failed run is useful environment evidence, though its artifacts remain in the temporary acceptance directory and are not part of the repository evidence bundle.

## Adversarial verifier controls, 2026-12-02

Advisor selected this local increment under receipt `resp_02f3604de9a39773016b0f8355e4f087d08e94be149c020aa2`. Positive controls verify a workload with one failed iteration and a permanent-fault run with all failures retained. Negative controls reject a dropped final event relabeled as an early duration stop, a duplicate iteration, a duplicate case assignment, a forged failure denominator, and a forged gate pass. The missing-event case exposed that duration termination was not checked against the configured duration; `soak.verify` now rejects that inconsistency. Reproduce with `python -m unittest discover -s tests -p test_verify_adversarial.py -v`.

These local controls reject the named internally inconsistent receipt mutations. Two explicit boundary controls also demonstrate that generic verification cannot reject a semantically degraded result when an adapter reports `passed: true`, or a coordinated event and summary rewrite by an actor who can edit the run directory. Those cases are expected to verify as internally consistent; they define the trust boundary, not evidence of semantic quality or authenticity. The README, Northstar and verifier documentation disclose these limits. Live-model/provider manipulation, externally anchored authenticity and broad anti-gaming remain untested; Northstar anti-gaming remains unknown with partial local evidence.

## Local test pipeline, 2026-12-02

The existing `.github/workflows/tests.yml` ran `python -m unittest discover -s tests -v` on GitHub Actions for pushes and pull requests. The workstation policy forbids hosted CI/CD, so the workflow was removed after its exact test command passed locally on CPython 3.11.14: 53 tests passed in 8.511 seconds. The same command also passed on CPython 3.14.0: 53 tests passed in 9.536 seconds. No hosted workflow was run. The Pages workflow is unchanged; this task does not modify its deployment paths.

## Self-soak fixture stability, 2026-12-02

The first 10-second self-soak failed because a 1 MB noisy fixture exceeded the adapter's 0.3-second timeout before the output-limit reader classified it; another ordinary adapter process also exceeded that timeout. Raw failure evidence remains in the temporary directory `soak-self-final-f308c1be36c44e3f809180fbe6bb1d3f`. Reducing the fixture output to 2 KB (still above the 1 KB limit) fixed the noise classification, but a second run confirmed the process-startup timeout was still too tight. The harness-only timeout was raised to 1 second. The 20-second rerun passed with 57 iterations: 12 pass, 12 fail, 11 malformed-output errors, 11 output-limit errors and 11 timeouts. Its verified run retained 45 failed iterations and failed the workload gate as expected. Evidence is in temporary directory `soak-self-final-stable-b168dcb329aa420ea4ed70ae5338c8ae`. This checks local subprocess fault classification only.

## Visual mark adjustment, 2026-12-02

Following Stan's direct feedback that the logo colors looked bad, the standalone mark was recolored from mint plus orange to a quieter teal and pale-aqua palette that stays within the site's dark green family. This is a user-authorized visual exception to the current Northstar scorecard; it does not change any product or research claim.

The site was captured locally in Chromium at 1440×1000 and 375×812. The header mark, navigation, hero and synthetic evidence panel rendered at both sizes; the desktop and narrow layouts showed no page overflow in the captured regions. The revised mark colors are coherent with the dark site palette. Captures were local previews, not a published site review.

## Final local candidate checks

On CPython 3.11.14, the exact `python -m unittest discover -s tests -v` command passed 55 tests in 9.890 seconds after adding executable demonstrations for both disclosed trust boundaries. The focused adversarial verifier module passed 9 tests. The Northstar contract checker passed with the contract still correctly marked draft. The RD README checker passed reciprocal language links, repository-local paths and visual markup in both READMEs. The controlled 20-second self-soak passed with 57 iterations across all five fault modes, and its run passed offline verification while correctly retaining 45 workload failures and a failed workload gate. A no-network wheel install into a fresh CPython 3.11 environment passed the four-case installed CLI run and offline verification outside the checkout; wheel SHA-256 `b62789533387ad69b84c4c038649df493e11ee50045383d4618f31f4f49e6b83`.

The verifier tests establish that internally inconsistent receipts are rejected and show that semantic correctness and protection against coordinated edits are outside the generic verifier's guarantees. The reviewer's requested gaps are demonstrated as limits, not left as unexamined behavior. The focused and full suites were run from the candidate worktree after commit `16490a4da294968ada5e3d4b6c903be7b5535962`; final review is bound to the subsequent committed revision.
