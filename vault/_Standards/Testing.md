---
type: standard
last_verified: 2026-12-05
---
# Testing Standard

## Before testing
Read `Projects/<p>/Testing.md` (start the app, commands, seed data, test accounts) and the feature card's **How to reach / How to test**. Missing or wrong → work it out, then **write it into the vault** so no session rediscovers it.

## Rules
1. **Evidence or it didn't happen.** Report the exact command and its result. "Should work" is not verification.
2. **Tests are the spec — don't bend them.** Never delete asserts, `.skip`, loosen matchers, special-case test inputs in production code, or bulk-update snapshots to get green. A wrong test is changed deliberately, with the reason stated, in its own commit.
3. **Red → green → refactor where feasible.** Write/adjust the test from the acceptance criteria first, watch it fail for the right reason, then implement. Once tests for a slice are agreed, treat them as read-only while implementing.
4. **Every bug fix gets a regression test** that fails before the fix and passes after.
5. **Test behaviour, not implementation.** Mock only true boundaries (network, clock, paid APIs, randomness). Never mock the unit under test.
6. **Right level.** Many fast unit tests → fewer integration tests on a real DB (container/branch) → a few E2E for critical journeys (sign-in, core flow, payment).
7. **UI changes are driven in a browser** (Playwright) along the feature card steps: happy path, one error path, empty state.
8. **Independent verification for Med/High risk:** a fresh-context `verifier` subagent follows the feature card without seeing your reasoning.
9. **Flaky test:** no retry-until-green. File in `Issues/`, quarantine with the issue link, fix the cause (timing, shared state, order dependence).
10. **Test data:** deterministic factories/seeds. Never real customer data. Never production.
11. **Secrets for tests** come from env/secret manager by name; test accounts are listed by name + where the password lives.
12. **Coverage is a signal, not a goal.** Prefer covering behaviour and edge cases (auth denied, invalid input, empty, concurrent, large) over line %.
13. **AI/LLM features need evals** as well as tests → [AI-Services](AI-Services.md).

## Before saying "done"
- Relevant unit + integration tests pass locally (and CI if present); lint and typecheck clean.
- New behaviour has at least one test at the right level.
- You exercised the feature the way a user would.
- Feature card "How to test" still accurate → bump `last_verified`.
