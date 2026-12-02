# Soak Northstar

Engineers running agent harnesses need to know whether a workflow remains correct and responsive across repeated use. A short smoke test can miss intermittent failures, drift and recovery defects. Soak gives the calling agent a bounded run, durable per-iteration evidence and an offline check of what the run establishes.

## The decision this document settles

Invest first in trustworthy, independently verifiable run evidence and workload-specific acceptance, before adding concurrency or persistent-session orchestration. This helps an engineer decide whether the tested harness and workflow met its stated quality and exposure gates. The strongest alternative is expanding runtime capabilities. Reverse this priority when matched trials show teams can already trust their evidence but cannot test a material class of sustained behavior with the sequential adapter.

## Product and research value

**Caller and request:** Codex asks Soak to run a fixed set of sanitized cases against a named harness and report whether correctness, exposure and latency gates held.

**Invocation:** `python -m soak.cli CONFIG.json --output RUN_DIR`, followed by `python -m soak.cli verify RUN_DIR`.

**Expected result:** one durable event per attempted iteration, a summary whose counts and gates can be recomputed offline, and explicit failure when evidence is incomplete or inconsistent.

The research question is whether repetition and auditable run evidence expose actionable failures beyond a team's existing short tests on the same task, candidate, evaluator and resource budget. Compare Soak with the team's current smoke/manual loop on matched, deterministic cases. The evaluator must accept a known-good outcome and reject a deliberately invalid one. Keep a confirmation subset out of tuning. Reversal evidence is no actionable failure found beyond the baseline across the predeclared workload and exposure, or a material failure of Soak's own accounting controls.

## Scorecard

```northstar-json
{
  "version": 1,
  "status": "draft",
  "stage": "pre-pmf",
  "job": "Harness engineers repeatedly exercise an agent workflow and decide whether it meets correctness, exposure, latency and recovery requirements.",
  "unit_cost": "Unknown. Measure local compute, provider usage and attributable operator review per verified run; no customer or funding data is recorded.",
  "funding": "Owner-funded research and maintenance. External payer and revenue evidence are unknown.",
  "value": {
    "id": "verified-runs",
    "rule": "Count distinct run IDs whose frozen workload completed, every assigned attempt has a terminal event, and an independent verifier recomputes the summary and all declared gates. Report eligible and rejected runs by reason.",
    "counter": "accepted-outcomes"
  },
  "economic": {
    "id": "cost-per-verified-run",
    "rule": "Attribute local compute, measured provider charges and operator review to each verified run. Report costs and unknown components separately. Undefined when no verified run or cost evidence exists.",
    "counter": "accepted-outcomes"
  },
  "supporting": [
    {
      "id": "accepted-outcomes",
      "rule": "Correctly accepted completed cases divided by all assigned cases, with failures, timeouts, malformed output and missing receipts retained in the denominator. Report counts and case-family distribution."
    },
    {
      "id": "integrity-controls",
      "rule": "Positive-control receipts accepted and negative-control receipts rejected divided by all preregistered verifier controls. Any false acceptance blocks trust in the verifier."
    }
  ],
  "non_goals": [
    {
      "decision": "Do not claim real-model reliability or endurance from synthetic fixtures or short smoke runs.",
      "signals": ["synthetic reliability", "endurance proven", "real-world reliability"]
    },
    {
      "decision": "Do not add concurrency or persistent-session orchestration until a matched workload demonstrates that sequential execution prevents a decision-relevant test.",
      "signals": ["concurrency first", "persistent sessions first"]
    }
  ],
  "tests": {
    "pivot": {
      "result": "unknown",
      "reason": "Prove a stable qualifying run ID and equivalent acceptance count across CLI and any future interface using one frozen receipt fixture."
    },
    "economic_link": {
      "result": "unknown",
      "reason": "No payer, revenue, or quantified avoided-work evidence exists. Record local and provider costs per verified run before asserting a funding benefit."
    },
    "anti_gaming": {
      "result": "unknown",
      "reason": "Local controls reject internally inconsistent event loss, duplicate iterations and assignments, forged failure denominators, and unearned gate passes; signed-run controls reject coordinated edits when the external key is available and strict mode rejects unsigned evidence. A fixture demonstrates that a semantically degraded adapter judgment can still pass because correctness belongs to the adapter. Key custody, compromised adapters and broader anti-gaming remain untested."
    }
  },
  "roles": {
    "founder": "Fund measured reliability research within an explicit runtime and provider budget; funding sustainability remains unknown.",
    "product": "Make repeated agent tasks and run evidence independently checkable by the calling agent.",
    "engineering": "Preserve every assigned attempt and make verifier failures reproducible from frozen run artifacts.",
    "user": "Supply a bounded workload and inspect which cases passed, failed or remain unverified."
  }
}
```

The economic link remains a hypothesis: reliable evidence could reduce repeated manual diagnosis or support a funded engineering decision. Measure that saved work against the same task and output quality before crediting value. A tempting false positive is a passing summary after a missing event was dropped. The verifier must reject it. A controlled injected failure may produce a correctly verified run with a failed workload outcome. This counts as useful evidence, not as an accepted harness outcome.

## Sustainability and verification

Keep the core dependency-light and local-first. Each real target run needs an operator-declared duration, request rate, concurrency, provider spend cap, version metadata and stop condition. The framework cannot claim a spend ceiling unless the adapter or provider enforces it. Grow through reproducible examples and independent reuse, measured by verified runs and citations rather than downloads alone.

The next experiment uses fixed sanitized cases, a positive control, deliberate receipt corruption, and a matched manual or existing-smoke baseline. Record revisions, environment, all attempts and cost inputs. A fixture-only pass validates evidence handling only. A later live study must compare an actual named harness on held-out task families with the same evaluator and budget, include independent review and report uncertainty before making reliability claims.
