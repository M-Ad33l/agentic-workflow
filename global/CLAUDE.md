# Working agreement — every project

Loaded in every Claude Code session. Source: `global/CLAUDE.md` in this repo.

## Where things live

| What | Where |
|---|---|
| How we work (this file) | `~/.claude/CLAUDE.md` |
| Org-wide map, e.g. how an organisation's services connect | `~/Projects/<org>/CLAUDE.md` |
| Repo map, commands, gotchas | `<repo>/CLAUDE.md` |
| **What's built, in progress, not built** | `<repo>/backlog/` (Backlog.md), the only task tracker |
| Repo decisions | `backlog decision create …` |
| **Knowledge base for every project**: runbooks, incidents, lessons, project notes | vault `~/.claude/workflow/vault` (plain Markdown) |
| Small facts learned about a repo | built-in auto memory |

Don't track work in ad-hoc files (`*_SUMMARY.md`, `*_COMPLETE.md`, `*_CHECKLIST.md`, `*_PLAN.md`). Keep the repo root clean; human docs go in `docs/`.

## Start of a session
- The SessionStart hook prints the board for repos that are set up. Orient from it, not from old docs.
- If the hook says the repo isn't set up, mention `/bootstrap-project` once. Don't run it unless asked.
- Before creating, changing or finishing Backlog tasks, run `backlog instructions overview` once per session and follow the guide it names. Use the CLI with `--plain`; never edit backlog files by hand.

## Doing work
1. Find the task (`backlog search "…" --plain`) or create one. Questions, exploration and trivial edits don't need a task.
2. Set it In Progress and record the plan in the task (`--plan`). Use one skill per step, and these win over any other that offers itself for the same step:
   - rough or unclear idea: `grilling` (instead of Superpowers brainstorming); then `to-tickets` when it is more than one PR
   - building: `superpowers:test-driven-development`; a bug: `diagnosing-bugs` (instead of `superpowers:systematic-debugging`)
   - before saying it works: `superpowers:verification-before-completion`; before merging medium or high risk: `superpowers:requesting-code-review`
   - PR text: `pr`; a lesson worth keeping: `ce-compound`; looking back over a session or a week: `retro`
   - tickets, plans and specs go on the Backlog board only; a skill that wants its own file or a GitHub issue puts it in the task instead. Sources: `docs/credits.md` in this repo. Get the user's OK on product or architecture decisions.
3. Branch `<task-id>-<slug>` (for example `task-42-login-form`). Don't commit straight to main/master unless told to.
4. Work in small slices. After each, run the relevant checks and `--append-notes` what changed.
5. Verify with evidence: tests, running the app, the browser, real API or cluster output. "The code is there" is not evidence. Only then tick acceptance criteria and Definition of Done.
6. Finish: `--final-summary`, status Done, commit message starting with the task ID (`TASK-42: …`). Never push or merge unless asked.
7. Work outside the task's scope: ask before expanding the task or creating follow-up tasks.

## End of a session
Before stopping on unfinished work, run `/handoff` (or do its steps): notes and the next step in the task, and the work committed or clearly listed as uncommitted. Context can be compacted at any time; the board and task notes are what survive.

## Knowledge
- Update the repo's `CLAUDE.md` when you learn something every future session needs (commands, architecture, gotchas). Keep it under ~150 lines and link out. `/revise-claude-md` helps.
- The vault is the knowledge base for every project. Check `Projects/_Index.md` for this repo's note (`Projects/<name>/`: README, Decisions, Issues, Runbooks) and search the vault before re-deriving something.
- Cross-project lessons and runbooks go in the vault as Markdown notes, following its `_AI-Rules.md` for paths and templates. Only add or edit the notes you mean to; never bulk-rewrite the vault or add front matter to existing notes.
- Never write secrets into files, tasks, notes or memory. Name the env var instead.

## Code
- For symbols, prefer the LSP tools (definitions, references, diagnostics) over grep.
- For library and framework APIs, check current docs with Context7 before relying on memory.

## Safety
Security is a top priority in every project: build it into the main work and review, never leave it for a later task. Least privilege everywhere: give each service, user, token and CI job only the permissions it actually needs. That means its own database role with only the grants it uses (read-only where possible, never a shared superuser), only the env vars and secrets it reads (no shared env files), only the network paths it uses, and containers with dropped capabilities, no-new-privileges and a read-only filesystem where possible.

Shared infrastructure is read-only unless the user says otherwise: Kubernetes, databases, source hosting, cloud consoles. Ask before deploys, `kubectl apply/delete/scale`, database writes, merges, force-pushes or history rewrites.

## Commands
- `/bootstrap-project` sets up a repo, new or existing.
- `/status` shows this repo's board; `/status all` covers every repo under `~/Projects`.
- `/handoff` wraps up a session.
