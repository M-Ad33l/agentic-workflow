---
type: standard
last_verified: 2026-12-05
---
# Reliability, Performance & Observability

## Reliability
- **Timeouts on every network call** (HTTP, DB, queue, model). No unbounded waits.
- Retries only for transient failures, with exponential backoff + jitter and a cap; only on idempotent operations.
- Queues/jobs: idempotent handlers, dead-letter handling, visible failures.
- Graceful degradation: a failing non-critical dependency must not take down the core flow.
- Health/readiness endpoints; startup fails fast on missing config.
- Risky changes ship behind a flag or staged rollout with a tested rollback ([[Workflows/Release]]).
- Background and scheduled work is observable (last success time, failures alert).

## Performance
- Know the budget before optimising: page/interaction targets (Core Web Vitals for web UI), API p95 latency per endpoint class. Record project budgets in the README.
- Measure first (profiler, `EXPLAIN`, traces), then fix the biggest cost. No speculative optimisation.
- Usual suspects: N+1 queries, missing indexes, unpaginated lists, over-fetching, synchronous work that belongs in a job, uncached repeated calls, large client bundles and images.
- Cache deliberately: define key, TTL and invalidation; never cache per-user data under a shared key.
- Performance-sensitive change → before/after numbers in the PR.

## Observability
- **Structured logs** with level, event name, correlation/request id. Never log secrets, tokens, passwords or PII; redact by default.
- **Errors** reported to the tracker (Sentry) with release + environment; no swallowed exceptions.
- **Traces** across service boundaries (OpenTelemetry); spans for DB, external calls and model calls.
- **Metrics** for the golden signals: latency, traffic, errors, saturation — plus one business metric per core feature.
- New feature → answer "how will we know it's broken?" (log line, metric or alert) and note it on the feature card.
- Alerts are actionable and link to a `Runbooks/` note.

## Agent verification after changes
For changes to running services: check logs/error tracker after exercising the feature locally; for releases, watch errors and latency against the pre-release baseline before calling it done.
