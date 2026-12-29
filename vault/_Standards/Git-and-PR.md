---
type: standard
last_verified: 2026-12-05
---
# Git & Pull Requests

AI makes large diffs cheap to write and expensive to review. Small batches are the main quality control.

## Branches and commits
- Never commit directly to the default branch unless the user says so. Branch per task: `<task-id>-<slug>` (for example `task-42-login-form`).
- One logical change per commit; the app builds and tests pass at each commit. Message starts with the task ID (`TASK-42: …`), imperative subject ≤ 72 chars, why in the body.
- Tests that define new behaviour are committed before or with the implementation — never weakened in the same commit as the code they test.
- Never commit secrets, `.env`, build output, large binaries, or unrelated files. Check `git status` and the staged diff before committing.
- Never push or merge unless asked. No `--force` push, `reset --hard` on shared branches, history rewriting, or `--no-verify` without explicit instruction.

## Pull requests
- Open a PR only when asked. Target: reviewable in ~15 minutes — roughly ≤ 400 changed lines; split larger work into stacked or sequential PRs. Mechanical changes (renames, formatting, generated files) go in their own PR.
- Description: **what** and **why**, how it was tested (commands + results), risk level, rollback, screenshots for UI, the task ID, vault notes updated.
- CI must be green: tests, lint, types, secret scan, dependency audit, migration lint where relevant.
- A human approves merges for Med/High risk. The author (human or agent) does not approve their own PR.

## Parallel agents
- One task per session; one git worktree per parallel session so agents never share a working directory.
- Don't run two agents on the same files. Merge small and often to avoid conflict pile-ups.

## Checkpoints
Before a risky step (large refactor, migration, dependency upgrade): commit or stash a known-good state so rollback is one command.
