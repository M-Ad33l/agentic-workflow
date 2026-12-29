---
type: standard
last_verified: 2026-12-05
---
# AI Services Standard (building LLM / agent / RAG features)

For product code that calls a model. Procedure: [AI-Feature](Workflows/AI-Feature.md). Pair with [Security-and-Permissions](Security-and-Permissions.md), [Testing](Testing.md), `Reliability-and-Observability`.

## Threat checklist (OWASP)
**LLM Top 10 (2025):** prompt injection · sensitive information disclosure · supply chain · data/model poisoning · improper output handling · excessive agency · system prompt leakage · vector/embedding weaknesses · misinformation · unbounded consumption.
**Agentic Top 10 (2026):** goal hijack · tool misuse · identity & privilege abuse · agentic supply chain · unexpected code execution · memory & context poisoning · insecure inter-agent communication · cascading failures · human-agent trust exploitation · rogue agents.

## Security controls
- Model output is untrusted input: validate against a schema, encode before rendering, never `eval` it or build SQL/shell/HTML from it unsanitised.
- Separate instructions from data: user/retrieved content goes in clearly delimited data sections, never concatenated into the system prompt.
- Tools exposed to a model: least privilege, credentials scoped to the **end user**, allowlisted actions and parameters, human confirmation for consequential actions (pay, send, delete, share).
- Apply the Rule of Two to the product's agents too.
- No secrets in prompts; assume the system prompt leaks.
- RAG: enforce the requesting user's permissions at retrieval time; keep provenance per chunk; sanitise ingested documents.
- Agent-run code only in a sandbox. Persistent memory writes are validated and attributable.

## Evals (tests for non-deterministic behaviour)
- An eval set lives in the repo (`evals/`): start with 20–50 cases drawn from real usage and real failures; add every production failure.
- Graders: code-based first (exact, regex, schema, tool-call assertions), model-based for fuzzy quality (with a rubric, spot-checked by a human), human review for calibration.
- **Regression evals** (should stay ~100%) run on every prompt, model, tool or retrieval change; **capability evals** track harder targets.
- Run multiple trials for flaky behaviours; grade outcomes, not the exact path.
- Record pass rate, latency, cost per run in the feature card or PR.

## Reliability
- Timeout on every call; retries with exponential backoff + jitter on 429/5xx/timeouts only; idempotent side effects.
- Validate structured output; on failure retry once with the error, then fail safely.
- Agent loops: max steps, max tokens/cost per request, clear stop condition, loop detection.
- Fallback model or path for outages; graceful degradation in the UI.

## Performance and cost
- Latency budget per feature; stream user-facing output.
- Cache stable prompt prefixes; smallest model that passes the evals; batch offline work.
- Per-request token + cost logging; per-user/tenant quotas; alerts on spikes.

## Operations
- Model IDs and prompts versioned in config/files, not scattered literals. The feature card names model + prompt version + last eval result.
- Trace every call (OpenTelemetry GenAI conventions: model, operation, input/output tokens, tool calls) with inputs redacted as needed.
- Model upgrade = code change: run evals, compare, record in `Log.md`.
- No user PII to a model provider without a recorded Decision (purpose, retention, provider terms).
- Users are told when they are interacting with AI; outputs that matter are reviewable and correctable.
