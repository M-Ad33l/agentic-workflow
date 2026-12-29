---
type: workflow
last_verified: 2026-12-05
---
# Workflow: AI Feature (eval-first)

Rules: [AI-Services](../AI-Services.md). Runs on top of [Feature](Feature.md); these steps are the additions.

1. **Define success before prompting.** What good output looks like, what must never happen, latency and cost budget. Write it in the task (shape: `_Templates/Eval-Plan`).
2. **Build the eval set first.** 20–50 cases: typical, edge, adversarial (injection attempts, off-topic, empty, very long). Choose graders: code checks first, model-graded rubric where needed.
3. **Baseline.** Simplest approach that could work (single call, clear prompt, structured output). Record eval score, latency, cost.
4. **Threat pass.** Walk the OWASP lists in [AI-Services](../AI-Services.md) for this feature: what untrusted content reaches the model, what tools/data it can touch, what the output flows into. Apply the Rule of Two. Add adversarial cases to the evals.
5. **Iterate** against the evals — prompt, context, tools, model choice. One change at a time; keep what improves the score. Add agent loops/tools only when the simple version demonstrably falls short.
6. **Harden.** Timeouts, retries, output validation, step/cost caps, fallback behaviour, user-facing failure states.
7. **Instrument.** Trace calls (model, tokens, latency, tool calls), cost per request, error reporting, a quality signal from users where possible.
8. **Verify + review** as in the Feature workflow, plus: regression evals pass; `security-reviewer` for anything with tools or private data.
9. **Document.** Feature card "AI" section: model ID, prompt version/location, eval command + last result, budgets, known failure modes. Decision note for provider/data-handling choices.
10. **Operate.** Production failures become eval cases. Model or prompt change → rerun evals, record in `Log.md`.
