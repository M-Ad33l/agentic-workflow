---
type: workflow
last_verified: 2026-12-05
---
# Workflow: Incident (production problem)

Priority: **stop the harm → restore service → understand → prevent**. Agents assist; the human decides production actions.

1. **Stabilise.** Is it ongoing? Fastest safe mitigation first: roll back, disable the flag, scale, block the bad input. Do not debug forward in production.
2. **Record as you go.** `Issues/<project>-<date>-incident-<slug>.md`: timeline (UTC), symptoms, impact, actions taken.
3. **Evidence.** Error tracker, logs, traces, recent `Log.md` entries and deploys. Read-only access; no production writes or data fixes without explicit approval.
4. **Diagnose.** Hypothesis → evidence for/against → next check. State confidence. Security or data exposure suspected → tell the human immediately; preserve logs; rotate affected secrets.
5. **Fix** via [[Workflows/Bugfix]] (reproduce, failing test, root cause, minimal fix) and the normal release path — no hot edits on servers.
6. **Verify recovery** against the original symptoms and metrics.
7. **Postmortem** (blameless) from `_Templates/Postmortem`: impact, timeline, root cause, what went well/badly, actions with owners. Feed back: regression test, alert, runbook, and a rule/check if an agent change contributed ([[Agent-Operations]]).
