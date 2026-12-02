<p align="center"><img src="site/assets/soak-mark.svg" alt="Soak: repeated agent runs with inspectable outcomes" width="420"></p>

# Soak

[简体中文](README.zh-CN.md) · [Official site](https://stancsz.github.io/soak/) · [Market position and maturity](docs/market-position.md) · [Unpublished research draft (PDF)](paper/main.pdf) · [LaTeX source](paper/main.tex) · [Product and research values](#product-and-research-values)

An agent workflow can pass a quick check and still fail on a later attempt, lose evidence, or slow down over time. Soak lets harness engineers repeat a bounded workload and independently verify each recorded outcome before deciding whether the workflow met its gates. The included adapter is synthetic; it does not test a real model.

## Run the example

Requires Python 3.11 or newer; no runtime dependencies.

**Caller and request:** Ask Codex, “Run Soak's synthetic example. Report the attempted iteration count, failures, and whether the saved evidence verifies.”

**Invocation:** Run the commands below from the repository root.

```sh
python -m soak.cli examples/synthetic.json --output runs/example
python -m soak.cli verify runs/example
```

**Expected result:** `summary.json` reports four iterations and zero failures; the verifier reports `verified: true`, four reconciled events and `authenticity: unattested`. This exercises Soak's CLI and accounting only; the adapter is synthetic and does not test a real model.

The output directory must not already exist. `events.jsonl` is flushed after each iteration, and `summary.json` records the final counts. Exit codes: 0 acceptance gates passed, 1 acceptance failed or no iterations, 2 configuration or filesystem error. A caught keyboard interrupt writes a failed summary; forced termination or filesystem failure may still leave an incomplete run. Manifests record configuration and framework implementation hashes.

Run `python -m soak.cli verify runs/example` to independently reconcile the saved event sequence, summary counts, latency and configured gates. Verification exits 0 for internally consistent evidence, including a correctly recorded failed workload, and 2 for missing or inconsistent evidence. The manifest omits adapter command arguments so credentials passed accidentally on the command line are not copied into the run. Its configuration hash covers the remaining run settings and cases. Keep the original configuration securely if exact replay is required. An unsigned run is reported as `authenticity: unattested`; this checks consistency, not the source of writable files.

For authenticated evidence, obtain at least 32 random bytes from a secret manager and inject them as an environment variable into both the runner and verifier. Add only its variable name to the JSON configuration, for example `"integrity_key_env": "SOAK_RUN_HMAC_KEY"`; never put the secret in the configuration or run directory. Soak writes an HMAC-SHA256 signature over the exact manifest, event log and summary bytes. Verify a signed run with `python -m soak.cli verify runs/example --require-authenticity`. Signed runs are authenticated automatically by ordinary verification; strict mode also fails closed on unsigned runs. The live preflight requires an available key of at least 32 UTF-8 bytes. Authentication proves these files match the holder of that external key; it does not prove the adapter judged output correctly, protect a compromised key, or enforce provider spend limits. Retain key access for later verification and manage key rotation outside Soak.

## Test a harness and model

Implement an adapter executable that reads one JSON case from stdin and writes one JSON object to stdout: `{"passed": true, "detail": "optional explanation"}`. The adapter invokes the actual harness and model, evaluates the result, and returns a boolean. Use stderr for diagnostics; Soak deliberately does not save stdout or stderr. Case IDs must be unique. Set `command` to an argument array, not a shell command; it runs from the current working directory. Each iteration launches a fresh process. For persistent-session or memory-leak testing, the adapter must connect to a separately managed persistent harness.

Configure duration, per-iteration timeout, interval, and optionally max_runs in JSON. Iterations run sequentially. `duration_seconds` stops scheduling; optional `drain_seconds` gives the final iteration a bounded completion window. Per-iteration timeout still applies. Cleanup can add a small overhead. Process descendants may survive a timeout depending on the operating system, so adapters must manage their own children. The framework does not enforce model spend or token budgets: use provider-side limits and an explicit bounded test budget. Never place credentials in configuration, cases, or adapter details. Events and summaries may contain case IDs and adapter details; store them appropriately.

Before a live workload, run `python -m soak.cli preflight CONFIG.json`. This checks for an explicit provider, harness, model ID and revision, request/time caps, a declared provider or gateway spend cap with an evidence reference, and an available external receipt-authentication key. It makes no provider calls. A passing preflight records the cap as operator-declared and unverified. Independently confirm enforcement before starting the run. The included clinic live config currently fails because it lacks target identity, spend-cap fields and a receipt key.

A passing run means only that the adapter reported success on every completed iteration. Design cases and checks for your workload, record model/harness versions and environment separately, and compare latency and failure patterns over time. See [the soak-testing skill](skills/soak-testing/SKILL.md).

## Model endpoint example

`examples/model_adapter.py` calls an OpenAI-compatible chat endpoint using only the standard library. Set `SOAK_BASE_URL` (including `/v1`), `SOAK_MODEL`, and optionally `SOAK_API_KEY` in the environment, then run:

```sh
cp examples/model.json CONFIG.json
python -m soak.cli preflight CONFIG.json
python -m soak.cli CONFIG.json --output runs/model-smoke
python -m soak.cli verify runs/model-smoke --require-authenticity
```

The example is intentionally incomplete for live use, so preflight reports missing target, spend-cap and integrity-key fields until you complete the private `CONFIG.json` copy. Set `integrity_key_env` to an environment variable holding a key from a secret manager; keep the value out of the config. Do not run the adapter against a live endpoint unless preflight returns `ready: true` and authoritative settings confirm the cap is enforced. The example permits at most five requests over 60 seconds after its fields are completed. Its check only tests whether the expected marker appears; replace cases and evaluation for meaningful acceptance. The endpoint may be a model server or an agent harness exposing this protocol. For CLI harnesses, implement the same JSON adapter contract described above. Model endpoint testing alone does not exercise an agent's tools, persistent state, or recovery behavior.

## Acceptance gates

Optional `gates` configuration supports `min_iterations`, `min_elapsed_seconds`, `max_failure_rate` (0 to 1), and `max_p95_seconds`. Missing failure-rate gates default to zero tolerated failures. Set minimum exposure explicitly for a real soak; a short smoke run proves only its observed exposure. Summaries include failure rate, nearest-rank p95 iteration latency and gate violations. See [the design and remaining acceptance work](docs/DESIGN.md).

## Self-test and real artifacts

```sh
python scripts/self_soak.py --duration 60 --output runs/self-soak
```

This injects pass, evaluation failure, malformed JSON, noisy output and timeout cases. The injected run should fail; the self-test receipt passes only if classifications and counts reconcile. It does not establish live-model or multi-hour reliability.

For deterministic retry recovery across fresh adapter processes, run `python scripts/recovery_soak.py --output runs/recovery-soak`. This exercises 100 local tasks with zero to two seeded transient failures, capped retries, shared task state and exactly-once result checks. It tests local recovery accounting, not a live agent or tool service.

To exercise retry exhaustion and deterministic repeatability, run `python scripts/recovery_soak.py --fault-mode permanent --output runs/recovery-exhaustion-a --repeat-output runs/recovery-exhaustion-b`. Each synthetic task must stop after the initial attempt plus two retries, record one terminal failure, and match the second run. The run's evidence gates allow the expected task failures. A passing experiment means the failure accounting is correct, not that the workload succeeded.

Adapter stdout and stderr are each limited by `output_limit_bytes` (default 65536). Oversized output fails the iteration. Timeout cleanup targets POSIX process groups or a live Windows parent tree; Windows descendants may escape when their parent has already exited. Adapters must manage their own persistent services. Exact p95 storage currently grows with iteration count.

For real artifact regression, see [the clinic subject](docs/clinic-subject.md). Set `SOAK_SUBJECT_ROOT` and run the provided clinic configuration. This checks existing sources and PDF headers; it does not render PDFs, evaluate visuals, verify research claims or regenerate the product. Missing files and paths outside the subject root fail the adapter.

## Isolated generation and validation trials

Run `python -m soak.trial examples/clinic-trial.json --output runs/clinic-trial` for one fresh synthetic clinic trial, or `python -m soak.cli examples/clinic-workflow.json --output runs/clinic-workflow` for three isolated iterations. Receipts distinguish generation and validation, record revision labels and source/artifact fingerprints, and leave missing validation unverified. See [configuration, failures and real-harness substitution](docs/isolated-trials.md).

## Install the framework

From a checkout, run `python -m pip install .` to install the independent framework package and the `soak` and `soak-trial` commands. The Python API is `soak.runner.run(config, output)` or `soak.trial.run_trial(config_path, output_path)`. Supply your own trusted adapter commands using absolute paths when working outside this checkout. The bundled example command is checkout-relative and needs either the repository root as its working directory or an absolute adapter path. Repository examples and subject-specific generators remain in the source checkout; `{repo}` resolves to the framework package parent and is intended for checkout-based examples, not arbitrary installed projects.

The agent skill is a separate source artifact at `skills/soak-testing/SKILL.md`; framework installation does not install or modify host skills. Current real-agent source-trial usage is documented in [the clinic CLI guide](docs/real-agent-clinic.md). Full visual workflow and Northstar skill changes remain separate acceptance work.

## Render and inspect bilingual demos

`python -m soak.trial examples/clinic-render.json --output runs/clinic-render` renders the retained synthetic agent drafts using locally installed Marp and Poppler. Missing dependencies produce an explicit failure receipt. Every page is rasterized; mechanical success leaves visual review unverified until a reviewer inspects the actual pages. See [the rendering guide](docs/rendered-clinic-trials.md) and [the scoped validation receipt](docs/rendered-clinic-validation.json). This is a rendering trial over retained sources, not fresh agent generation or generated UI mockups.

## Fresh integrated clinic trial

`python -m soak.trial examples/clinic-integrated.json --output runs/clinic-integrated` runs fresh approved synthetic source generation, source validation, bilingual PDF rendering and mechanical validation in one isolated workspace. Requires the native Codex executable environment variable and local rendering dependencies described in [the integration guide](docs/integrated-clinic-trials.md). Stage failures retain their receipts; original source hashes and styled derivatives are checked separately. [The scoped acceptance record](docs/integrated-clinic-validation.json) includes one real integrated trial and review of all 18 pages. This does not establish endurance or finished UI-demo quality.

## Product and research values

Product value is a minimal, inspectable repetition loop with durable event accounting and explicit gates for exposure and latency.

- **Bounded runs:** duration, per-iteration timeout, interval, drain window, and maximum run count are explicit.
- **Inspectable evidence:** event log and summary preserve outcomes and gate violations.
- **Honest acceptance:** a pass means the configured adapter reported success for completed iterations.
- **No unsupported endurance claims:** the 18-page clinic trial was one bounded exercise, not an endurance or reliability study.

[Unpublished research draft (PDF)](paper/main.pdf) · [LaTeX source](paper/main.tex). Not submitted to arXiv; no identifier is claimed.

## Feedback

Report bugs or request changes on the [Soak issue tracker](https://github.com/stancsz/soak/issues). Include the Soak version or commit, command, operating system and Python version, a redacted configuration, and the verifier output. Remove credentials, private case content and sensitive adapter details before sharing logs.
