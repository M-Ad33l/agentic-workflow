---
type: workflow
last_verified: 2026-12-05
---
# Workflow: Software Factory (autonomous background agents: spec in → reviewed pull request out)

A factory is an operating model, not a tool: agents carry approved work from spec to a reviewed pull request; **humans own the specs and the merge**. It multiplies whatever discipline exists, so it is the last thing to switch on, not the first.

## Autonomy ladder (where a project stands)
| Level | Human does | Agent does |
|---|---|---|
| 1 Assist | Writes code, asks questions | Explains, suggests |
| 2 Pair (default) | Directs each task, reviews as it goes | Implements in session |
| 3 Delegate | Approves spec + plan, reviews PR | Whole task in one supervised session |
| 4 Factory | Approves specs, merges PRs | Queue of tasks, background, in parallel |
| 5 Dark factory | Writes specs, curates scenarios only | Everything, no human code review |
Target: 3–4. Level 5 needs holdout scenario suites and service doubles most projects don't have; not recommended here.

## Readiness checklist (all true before level 4 for a project)
- [ ] Test suite is trustworthy and fast; CI runs tests, lint, types, secret scan, dependency audit.
- [ ] Feature cards and `Testing.md` are current (`/vault-audit` clean).
- [ ] Protected branch: nothing reaches the default branch without a PR and human approval.
- [ ] Agents run sandboxed (worktree/container), with no production credentials.
- [ ] Acceptance tests the agent must not edit are listed in `.claude/protected-paths` (holdout).
- [ ] Per-run limits set: max turns/time/spend; concurrency cap (start with 2–3).
- [ ] Recent level-3 work on this project needed few corrections.

## The line (the queue is the repo's Backlog.md board)
A task is **ready** when it has acceptance criteria and a plan, and the human added the label `ready`. Board statuses stay as they are (To Do → In Progress → Done); labels carry the factory state: `ready`, `review`, `blocked`.
| Station | Who | Output | Gate |
|---|---|---|---|
| Intake / triage | Human or agent | Task in To Do: problem, value, size guess | — |
| Spec | Agent drafts (`/feature-start`), human edits | Task with Given/When/Then criteria + plan | **Human adds `ready`** |
| Build | Implementer agent (`/factory-run`) | Branch `<task-id>-<slug>`, small commits, tests from criteria | Guards + protected paths |
| Verify | `verifier` subagent + CI | Evidence per criterion in the task notes | All green |
| Review | `code-reviewer` (+ `security-reviewer` by risk) | Findings resolved; label `review` | Risk-scaled: High risk always adds a human reviewer |
| Document | `vault-keeper` | Cards, Log, Data-Model | Lint clean |
| Merge / release | **Human** | Merged PR, task Done | [[Workflows/Release]] |

## Rules of the line
1. **Only `ready` tasks are built.** No criteria, no work. Tasks are small: one PR, reviewable in ~15 minutes.
2. **One task, one branch, one worktree, one agent.** Tasks touching the same files are not run in parallel.
3. **Writer ≠ reviewer ≠ verifier.** Separate contexts; reviewers get the diff and criteria only.
4. **Evidence over code.** A PR carries a criteria ↔ evidence table (test names, commands, screenshots), not just a diff.
5. **Holdout scenarios.** Acceptance tests are written from the criteria before/independently of the implementation and are read-only to the implementer.
6. **Stop, don't improvise.** Guard prompt, High-risk action, ambiguity, repeated failure, scope growth → label `blocked` with the reason in the task notes. A blocked task is a good outcome.
7. **High-risk work stays at level 2–3** (schema/data, auth, payments, secrets, infra) regardless of readiness.
8. **Structured handoffs.** Each station writes its result where the next reads it: task criteria → task notes → PR body → `Log.md`.
9. **Budget and concurrency caps** are set per run. Review capacity is the real bottleneck: never queue more than the human can review that day.
10. **Every escaped defect improves the line:** new test/scenario, tighter criteria, new guard, or lower autonomy for that area ([[Agent-Operations]] rule lifecycle).

## Running it
- Interactive: `/factory-run next` in a session on the repo.
- Background/parallel: one headless session per task in its own worktree, with `BRAIN_FACTORY=1` (guards deny instead of asking) and a turn/spend cap. Example: `BRAIN_FACTORY=1 claude -w task-42 -p "/factory-run TASK-42" --max-turns 80`.
- Review queue: tasks labelled `review`. Daily: merge, or send back with notes (remove `review`, add the feedback to the task, keep `ready`).

## Metrics (monthly, in the project `Log.md`)
Tasks done · first-pass merge rate · blocked rate and reasons · rework after merge (reverts/hotfixes) · PR size · human review minutes per PR. Falling first-pass rate or rising rework → shrink tasks or step down a level.
