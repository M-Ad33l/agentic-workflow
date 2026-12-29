---
type: standard
last_verified: 2026-12-05
---
# Code Review (of AI- or human-written code)

AI-written code reads cleanly and still hides more defects than it appears to; fluent code is not evidence of correctness. Review against intent, not against how plausible it looks.

## How
1. **Intent first.** Read the task's acceptance criteria before the diff. Unknown intent → ask; don't infer it from the code.
2. **Automated gates first:** build, tests, lint, types, secret scan. Don't spend review effort on what a tool can catch.
3. **Fresh context.** The reviewer must not be the session that wrote it: use the `code-reviewer` subagent or `/code-review`. Give it the diff and the acceptance criteria — not your conclusions.
4. **Read in dependency order:** data model → data access → domain logic → API → UI → tests.
5. **Verify claims.** "Tests pass" → look at the run. "Handles X" → find the line and the test.

## Checklist
**Correctness** — meets each acceptance criterion; edge cases (empty, null, zero, huge, duplicate, concurrent, time zones); error paths; no silent catch-and-ignore.
**Tests** — would fail if the behaviour broke; not weakened, skipped or tautological; no test-only branches in production code.
**Security** — authz on every new path; input validated; no injection; no secrets; no new unreviewed dependency ([Security-and-Permissions](Security-and-Permissions.md)).
**Data** — migrations follow [Database](Database.md); queries indexed; transactions correct; no N+1.
**AI-specific smells** — invented APIs/options/packages; duplicated logic that already exists in the codebase; over-engineering and unrequested features; stale patterns from older library versions; comments that restate code; dead code; changes outside the task's scope.
**Operability** — timeouts, logging without PII, feature flag / rollback path (`Reliability-and-Observability`).
**Maintainability** — follows local conventions; names say what things are; smallest change that works.
**Docs** — vault notes updated per [Knowledge-Maintenance](Knowledge-Maintenance.md).

## Reporting findings
Each finding: file:line, what is wrong, a concrete failure scenario, suggested fix. Rank: **blocker** (wrong, insecure, data loss) · **should-fix** · **nit**. No findings → say what was checked.

## Author's duties
Fix or explicitly answer every blocker/should-fix. Never dismiss a finding because tests pass. Unresolved items go in the final summary.
