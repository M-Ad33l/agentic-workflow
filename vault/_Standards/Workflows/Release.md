---
type: workflow
last_verified: 2026-12-05
---
# Workflow: Release / Deploy

Agents prepare releases; a human triggers production unless the project's runbook explicitly delegates it.

**Before**
- CI green on the exact commit: tests, lint, types, secret scan, dependency audit.
- Migrations reviewed per [[Workflows/DB-Change]]; expand steps go out *before* code that needs them; contract steps only after confirmation.
- New env vars/secrets exist in the target environment (by name; set by the human).
- Risky features behind flags, default off.
- Rollback path written down: previous version/tag, how to revert, whether migrations are backward compatible.
- Release notes: user-visible changes, migrations, flags, known risks.

**During**
- Staging first where it exists; smoke-test the changed features from their cards.
- Deploy gradually if the platform supports it; watch errors and latency against the pre-release baseline.

**After**
- Smoke-test production (read-only checks unless told otherwise).
- Error tracker and logs quiet for the agreed watch window.
- `Log.md` line with version/commit, migrations applied, flags changed. Update `Runbooks/` if the procedure differed from what was written.

**Rollback triggers:** error rate or latency clearly above baseline, failed smoke test, data integrity doubt. Roll back first, investigate after ([[Workflows/Incident]]).
