# Agent evaluation and soak alternatives

**Reviewed:** 2026-12-01. Sources are first-party documentation. This is a documentation comparison, not an execution benchmark. No competing product was installed or run. Selection criterion: a tool or documented workflow that overlaps repeated agent/model evaluation, long-duration reliability, trace inspection, or experiment repetition.

| Alternative | Documented capability relevant to repeated agent use | Gap Soak could address | Limitation of this comparison |
|---|---|---|---|
| Grafana k6 | Defines soak testing around extended average load, availability, performance and resource degradation. Examples use multi-hour plateaus and recommend backend monitoring. | Agent-case adapters and outcome receipts that pair correctness with exposure, failures and latency. | k6 is a load-testing reference and runtime, not an agent semantic evaluator. No runtime comparison was performed. |
| OpenAI agent evaluations | Recommends tracing model, tool, guardrail and handoff actions, turning failures into repeatable tests, and running the same representative cases before and after changes. | A bounded repeated-use runner with local, durable attempt accounting and offline summary checks across adapters. | The guide is a workflow, not evidence of an OpenAI endurance service or direct product comparison. |
| Promptfoo | Documents test cases, providers and assertions, with evaluation repeats and time limits in its configuration reference. | Long-duration exposure gates and local receipt verification around a workload-specific adapter. | Config reference establishes available concepts, not relative reliability or usability. |
| UK AISI Inspect | Preserves completed samples when runtime errors occur, documents retry and crash-recovery handling, and distinguishes incomplete logs from terminal errors. | A smaller dependency-free adapter boundary for bounded repeated harness checks and simple JSONL receipts. | Inspect has broader evaluation and recovery features. No head-to-head or lifecycle comparison was run. |
| LangSmith | Supports experiment repetitions to account for LLM variability and configurable concurrency, plus result comparisons. | A local-first, provider-neutral soak loop whose evidence can be checked without a hosted experiment service. | Documentation shows configuration options, not an advantage in cost, control or reliability. |

## Decision from the comparison

These sources establish that repeat evaluation, trace-level checks, retries, concurrency, and long-duration resource monitoring are already addressed across adjacent tools. Soak should not compete as a general evaluation platform or load generator. Its testable niche is simple local repeated agent-task execution with explicit bounded exposure, adapter portability, and independently recomputable receipts. The documentation does not establish that users need this niche or that Soak is easier or more effective.

The next discriminating experiment is a matched workflow study against one existing team smoke/evaluation loop and one relevant evaluation tool. Freeze the harness, model, evaluator and case families. Include failure recovery and repeated-use cases, expose both systems to the same inputs and provider budget, and measure accepted outcomes, interventions, diagnosis time, cost and resource drift. A small exploratory comparison may select cases but cannot support a broad superiority claim. If existing tools already provide equally trusted receipts and the same repeated-use signal, prioritize integration or stop the standalone direction.

## Sources

- [Grafana k6 soak testing](https://grafana.com/docs/k6/latest/testing-guides/test-types/soak-testing/) describes multi-hour durations, availability, degradation and resource monitoring.
- [OpenAI agent workflow evaluations](https://developers.openai.com/api/docs/guides/agent-evals) describes traces and repeatable before/after tests on representative cases.
- [Promptfoo configuration reference](https://www.promptfoo.dev/docs/configuration/reference/) documents evaluation cases, providers, assertions and repeat/time-limit options.
- [Inspect error handling](https://inspect.aisi.org.uk/handling-errors.html) documents runtime errors, retained completed samples, retries and crash recovery.
- [LangSmith experiment repetitions](https://docs.langchain.com/langsmith/repetition) describes repetitions for variable LLM outputs.
