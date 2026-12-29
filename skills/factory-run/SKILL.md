---
name: factory-run
description: Software-factory run - take one Backlog task labelled `ready` (approved criteria and plan) and carry it to a verified, reviewed branch without further input.
argument-hint: [task id or "next"]
disable-model-invocation: true
---
Run the factory on task: $ARGUMENTS

Follow `~/.claude/workflow/vault/_Standards/Workflows/Software-Factory.md`. Use the `backlog` CLI with `--plain`; never edit backlog files by hand. Contract:
1. **Pick.** The named task, or the first To Do task labelled `ready` (`backlog task list --plain`). It must have acceptance criteria and a plan. Missing either, or no `ready` label → stop and report; never invent them.
2. **Claim.** Status In Progress. Work on branch `<task-id>-<slug>` (in a worktree if one was provided) — never the default branch.
3. **Build** per `Workflows/Feature.md` steps 5–8: slices, tests from the criteria first, small commits starting with the task ID, `--append-notes` after each slice. Paths in `.claude/protected-paths` are read-only.
4. **Gates (all must pass):** full tests + lint + types; feature exercised per its card; `code-reviewer` (and `security-reviewer` when triggered) with blockers resolved; vault updated via `vault-keeper`.
5. **Stop conditions — halt, label the task `blocked` with the reason in its notes, and report:** a guard denied or asked for approval; the task needs a High-risk action (schema/data, auth, secrets, deploy); two failed attempts at the same problem; the criteria are ambiguous or wrong; scope grows beyond the task.
6. **Deliver.** Push the branch and open a PR only if this run was told it may; otherwise leave the branch ready. PR body or task notes: criteria ↔ evidence table, tests run, risk, rollback, vault notes changed.
7. **Record.** Label `review`, evidence in the task notes, one `Log.md` line. A human merges and sets Done.
