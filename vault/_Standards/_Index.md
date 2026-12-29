---
type: router
kit_version: 2.1
last_verified: 2026-12-05
---
# Standards Router: which standard applies to which kind of work (agents: start here)

**Rule zero:** never read all of `_Standards/`. Pick the matching rows, read only those files (usually AI-SDLC + 1 workflow + 1–2 topics). See [Context-Budget](Context-Budget.md).

How this fits the rest: the working agreement (`~/.claude/CLAUDE.md`) says **how work is tracked** (the repo's Backlog.md board, branches, handoff). This vault says **how work is done well** (the notes below) and holds **what is known** about each project.

## 1. Always (once per session of project work)
[AI-SDLC](AI-SDLC.md) — the development process every task follows with AI agents: phases, risk tiers, human gates, definition of done.

## 2. Pick the workflow for the kind of work
| Work | Workflow |
|---|---|
| New feature / behaviour change | [Feature](Workflows/Feature.md) |
| Bug | [Bugfix](Workflows/Bugfix.md) |
| Schema, migration, data backfill | [DB-Change](Workflows/DB-Change.md) |
| LLM / agent / RAG feature | [AI-Feature](Workflows/AI-Feature.md) |
| Autonomous agents building features end to end on their own: queue of ready tasks, background/parallel agents, unattended runs, the agent hands back a pull request (PR) for review | [Software-Factory](Workflows/Software-Factory.md) |

## 3. Pick topic standards the task touches
| Touches… | Read |
|---|---|
| Tests, verifying a feature | [Testing](Testing.md) |
| Tables, queries, ORM, migrations | [Database](Database.md) |
| Auth, secrets, input handling, permissions, MCP/tools | [Security-and-Permissions](Security-and-Permissions.md) |
| Adding/upgrading packages, CI actions, containers | [Dependencies-and-Supply-Chain](Dependencies-and-Supply-Chain.md) |
| Calling a model, prompts, agents, RAG, evals | [AI-Services](AI-Services.md) |
| Branches, commits, PRs | [Git-and-PR](Git-and-PR.md) |
| Reviewing a diff (yours or someone's) | [Code-Review](Code-Review.md) |
| Finishing any task that changed behaviour | [Knowledge-Maintenance](Knowledge-Maintenance.md) |
| Long session, big context, parallel agents, autonomy | [Agent-Operations](Agent-Operations.md) |
| Too much to read: big context, the agent gets worse as its context fills, what to load when; long sessions, parallel agents | [Context-Budget](Context-Budget.md) |

## 4. Per-project knowledge — `Projects/<project>/` (active project only)
The project folder is the one named like the repo folder (or the name on a `Vault-Project: <name>` line in the repo's CLAUDE.md).
| File | Holds |
|---|---|
| `README.md` | What it is, stack, status, where things are (read first) |
| `Testing.md` | Run locally, test commands, test accounts (names only) |
| `Features/_Index.md` → `Features/<x>.md` | How to reach + test each feature |
| `Data-Model.md` | Tables, migration log, open contract steps |
| `Log.md` | Append-only: one line per finished task (read last ~10) |
| `Decisions/` `Issues/` `Runbooks/` | Search by keyword; don't list-read |
Not in the vault: tasks, plans and status. Those live in the repo's `backlog/` (Backlog.md CLI), the only task tracker.

## 5. Precedence
1. User's explicit instruction now → 2. the working agreement (`~/.claude/CLAUDE.md`) and repo `CLAUDE.md` → 3. project notes → 4. `_Standards/` → 5. general practice.
Facts (routes, commands, env names): **code beats vault** — fix the note and say so.
A project may override a standard: record it in `Projects/<p>/Decisions/` and link it from the project README.

## Extending
New standard = one file here (≤150 lines, `type: standard`, `last_verified`) + one row above. Nothing else loads it.

This is a selection: the standards the skills and review agents here rely on.
