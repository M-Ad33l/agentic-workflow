---
name: bootstrap-project
description: Set up the current repo for the standard Claude workflow (Backlog.md board, CLAUDE.md, docs/ layout, stack-specific connectors), or bring an existing repo up to it and build an inventory of what is already built versus not built. Use when the user runs /bootstrap-project or asks to set up, onboard or bootstrap a repo for this workflow. Safe to re-run; it only fills gaps.
---

# Bootstrap a repo

Goal: every future session in this repo starts from an accurate board (built / in progress / not built), a short accurate `CLAUDE.md`, and the connectors its stack needs. Works for new and existing repos.

Helpers: `~/.claude/workflow/bin/` (`detect-stack`, `backlog-defaults`, `workflow-status`), templates in `~/.claude/workflow/templates/`, connector catalog in `~/.claude/workflow/catalog/connectors.md`.

## 1. Look before touching anything

From the repo root run `~/.claude/workflow/bin/detect-stack` (JSON) and `git status --short | head -40`.

Pick the mode:
- **New**: almost no commits or code yet.
- **Existing**: everything else. Also gets the inventory in step 4.
- **Audit**: `backlog/` already exists. Never re-init; only fill what's missing (defaults, CLAUDE.md sections, connectors) and offer a fresh inventory if the board looks stale.

## 2. Propose, then wait for a yes

Show one compact plan and wait for approval before writing anything:
- **Create**: `backlog/` (via `backlog init`), `CLAUDE.md` (new, or which sections get added to the existing one), `docs/` if missing.
- **Move**: root-level docs from `root_docs` that you'd `git mv` into `docs/archive/` (list them; never delete docs). Mention stray `root_logs` and suggest adding `*.log` to `.gitignore`, but don't delete them.
- **Connectors**: catalog entries that match the detected stack and the env vars each one needs.
- **Inventory** (existing repos): you'll draft a built / not-built table for them to confirm before any task is created.
- **Commit**: one commit `chore: set up Claude workflow` containing only the files this skill creates or moves. Ask: current branch (default), a new branch, or leave uncommitted. Point out if the current branch is main/master. Pre-existing uncommitted changes are never included.

## 3. Create the skeleton

1. `backlog init "<repo name>" --defaults --integration-mode cli --agent-instructions none`
   (The global CLAUDE.md already tells agents how to use Backlog.md; don't add per-repo agent files.)
2. `~/.claude/workflow/bin/backlog-defaults` sets offline board reads, the six standard statuses and the project-wide Definition of Done.
3. `CLAUDE.md`:
   - Missing: write it from `templates/CLAUDE.project.md`, filled only with facts you verified in the repo (package scripts, Makefile, Dockerfiles, CI config, k8s manifests, env var *names*). Leave out anything you couldn't verify.
   - Exists: keep its content; add only missing sections. If `AGENTS.md` exists, keep it and link to it.
   - Under ~150 lines. Link to docs instead of copying them.
4. `docs/` plus the approved `git mv` into `docs/archive/`. Then find links to the moved files (`grep -rn "<old name>" --include=*.md .`) and fix them.
5. Connectors: apply the approved catalog entries (`.mcp.json` with `${VAR}` references, or `claude plugin install <name>@claude-plugins-official --scope project`). Never write secret values anywhere.

## 4. Inventory (existing repos)

Build an honest picture of what's built and what isn't. Sources, most trusted first:
1. The code and its tests: what exists and runs.
2. Git history: `git log --no-merges --format='%h %cs %s' -300`.
3. Uncommitted and untracked work (`git status`): in progress by definition.
4. Old plans, checklists and notes (`docs/`, root docs, `TODO`, `ROADMAP`, the vault's `Projects/<repo>/` Issues and Decisions). These are claims to check against 1–3, not facts.
5. `TODO`/`FIXME` comments: count plus the notable ones.

For a large repo, split the reading by area (one subagent per top-level service or package) and merge the results.

Draft a table for the user: **Built** (feature-level, one line each, with evidence such as a file path or commit), **In progress** (uncommitted or half-done), **Not built** (planned but not in the code), **Unclear** (needs the user). Feature-level, roughly 10–40 rows, never one row per commit.

After the user confirms or edits it, run `backlog instructions task-creation` and create:
- Built: `backlog task create "<feature>" -s Done -l imported --no-dod-defaults --notes "Evidence: …"`
- In progress: status `In Progress`, notes on what exists and what's missing.
- Not built: To Do tasks with a description, one `--ac` per acceptance criterion, and priority if known.
- Unclear: To Do with label `needs-triage`.

Save the confirmed table with `backlog doc create "Inventory <YYYY-MM-DD>"` so the reasoning survives.

## 5. Verify and report

- `~/.claude/workflow/bin/workflow-status` should show the imported tasks.
- Commit as agreed, staging only this skill's files (`git add backlog CLAUDE.md docs .mcp.json .claude/settings.json` as applicable, then check `git diff --cached --stat`).
- Report: files created and moved, task counts per status, connectors added, env vars the user still needs to set, and anything left undecided.
- If the vault has no `Projects/<repo>/README.md`, offer (don't do unasked) to add one following the vault's `_AI-Rules.md`, linking to this repo's board.
