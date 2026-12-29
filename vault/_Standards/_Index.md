---
type: router
kit_version: 2.1
last_verified: 2026-12-05
---
# Standards Router: which standard applies to which kind of work (agents: start here)

**Rule zero:** never read all of `_Standards/`. Pick the matching rows, read only those files (usually AI-SDLC + 1 workflow + 1–2 topics). See [[Context-Budget]].

How this fits the rest: the working agreement (`~/.claude/CLAUDE.md`) says **how work is tracked** (the repo's Backlog.md board, branches, handoff). This vault says **how work is done well** (the notes below) and holds **what is known** about each project.

## 1. Always (once per session of project work)
[[AI-SDLC]] — the development process every task follows with AI agents: phases, risk tiers, human gates, definition of done.

## 2. Pick the workflow for the kind of work
| Work | Workflow |
|---|---|
| New feature / behaviour change | [[Workflows/Feature]] |
| Bug | [[Workflows/Bugfix]] |
| Schema, migration, data backfill | [[Workflows/DB-Change]] |
| LLM / agent / RAG feature | [[Workflows/AI-Feature]] |
| Refactor, dependency or framework upgrade | [[Workflows/Refactor-and-Upgrade]] |
| Release / deploy | [[Workflows/Release]] |
| Production problem | [[Workflows/Incident]] |
| Project has no/partial knowledge notes | [[Workflows/Project-Onboarding]] |
| Autonomous agents building features end to end on their own: queue of ready tasks, background/parallel agents, unattended runs, the agent hands back a pull request (PR) for review | [[Workflows/Software-Factory]] |

## 3. Pick topic standards the task touches
| Touches… | Read |
|---|---|
| Tests, verifying a feature | [[Testing]] |
| Tables, queries, ORM, migrations | [[Database]] |
| Auth, secrets, input handling, permissions, MCP/tools | [[Security-and-Permissions]] |
| Adding/upgrading packages, CI actions, containers | [[Dependencies-and-Supply-Chain]] |
| Calling a model, prompts, agents, RAG, evals | [[AI-Services]] |
| Module boundaries, API contracts, error handling | [[Architecture-and-API]] |
| Timeouts, retries, logging, metrics, performance | [[Reliability-and-Observability]] |
| Branches, commits, PRs | [[Git-and-PR]] |
| Reviewing a diff (yours or someone's) | [[Code-Review]] |
| Finishing any task that changed behaviour | [[Knowledge-Maintenance]] |
| Long session, big context, parallel agents, autonomy | [[Agent-Operations]] |
| Too much to read: big context, the agent gets worse as its context fills, what to load when; long sessions, parallel agents | [[Context-Budget]] |
| What to remember where; OpenMemory; auto memory | [[Memory-Architecture]] |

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
Agent setup (skills, subagents, hooks, tools) lives at the top of this repo; the vault's own tools are in `_System/tools/`.
New standard = one file here (≤150 lines, `type: standard`, `last_verified`) + one row above. Nothing else loads it.
