---
type: standard
last_verified: 2026-12-05
---
# Agent Operations (how agents are run)

## Autonomy levels
| Level | Agent may | Use for |
|---|---|---|
| 0 Plan-only | Read, search, propose | Unknown codebase, High-risk design, anything ambiguous |
| 1 Supervised (default) | Edit files, run tests/linters; asks for push, deploy, migrate, deletes | Normal development |
| 2 Auto in sandbox | Run without prompts inside a container/worktree with no secrets and no prod access | Long mechanical tasks, experiments |
Higher autonomy requires stronger containment, not more trust. High-risk actions keep their human gate at every level. Shared infrastructure (Kubernetes, databases, source hosting, cloud consoles) is read-only unless the user says otherwise.

## Session hygiene
- One task per session; `/clear` or a new session between unrelated tasks.
- Explore → plan → build → verify → review → document. For anything beyond a small fix, the plan is shown before code is written.
- Give the agent a way to check its own work (tests, a command, a screenshot) — the largest single quality lever.
- Two failed attempts at the same fix → stop, restate the problem, try a different approach or ask. Don't loop.
- Blocked by a permission, missing access or failing guard → report it; never work around a guard.
- Context filling up or drifting → `/handoff`, then fresh session ([[Context-Budget]]).

## Subagents (separate context windows)
| Agent | Use |
|---|---|
| `code-reviewer` | Fresh-context review of a diff against acceptance criteria |
| `security-reviewer` | Security pass on sensitive changes |
| `verifier` | Independently follows the feature card to test |
| `vault-keeper` | Applies vault updates so the main context stays small |
Brief them with goal, files and criteria — not your conclusions. Their reports can be wrong: spot-check before relying on them.

## Parallel work
One git worktree per concurrent session; never two agents on the same files; merge small and often.

## Rule lifecycle (how this system improves)
1. Agent makes a mistake once → fix it, move on.
2. Same mistake twice → add **one specific, checkable rule** in the most specific place (feature card > project note > repo `CLAUDE.md` > standard > global rules).
3. Rule violated again, or the cost of violation is high → **enforce** it: hook, permission rule, lint, CI check, or test.
4. Monthly: prune rules that are obsolete, duplicated, vague, or now enforced by tooling. Shorter rule sets are followed better.
Record rule changes in the relevant `Log.md` (project) or `_Standards/Changelog.md` (global).

## Measuring (lightweight)
Per project, glance monthly at: reverts/hotfixes after agent changes, CI first-pass rate, PR size, stale feature cards from `/vault-audit`, repeated corrections you had to give. Trend worsening → tighten gates or shrink batches.

## Cross-tool
Rules that any coding agent should follow go in the repo's `AGENTS.md`; `CLAUDE.md` imports it. The vault stays the single source for project knowledge regardless of tool.
