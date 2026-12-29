---
name: handoff
description: Wrap up a work session so the next session (or person) can continue without re-discovering anything. Updates the Backlog.md task notes, status and next step, commits this session's work, captures lessons, and prints a short handoff summary. Use when the user runs /handoff or says to wrap up, hand off, or stop for now.
---

# Handoff

The user running `/handoff` is the request to commit this session's work. Never push or merge.

## 1. Gather the facts
- `~/.claude/workflow/bin/workflow-status` for the board.
- `git status --short` and `git diff --stat`: separate what **this session** changed from changes that were already uncommitted when it started (if unsure, ask). Only this session's changes get committed.
- Recall which tasks this session touched. If code changed but no task covers it, propose either creating a task (status Done or In Progress, with notes) or calling it out-of-band work.

## 2. Update each task touched
Run `backlog instructions task-execution` (and `task-finalization` if anything is finished) and follow it:
- `--append-notes`: what changed, where we stopped, what's left, the exact next step, and any gotchas found.
- `--plan` if the approach changed.
- Tick acceptance criteria and Definition of Done items **only with evidence** from this session (tests run, app exercised, output checked).
- Mark Done only when everything is verified and a `--final-summary` is written. Otherwise leave it In Progress.

## 3. Capture knowledge
- Something every future session in this repo needs (a command, a gotcha, an architecture fact) goes into the repo `CLAUDE.md`, briefly.
- A lesson that applies across projects goes into the vault (`~/.claude/workflow/vault`) as a Markdown note, following the vault's `_AI-Rules.md` for paths and templates. Touch only the note you're adding or updating.
- Never write secrets anywhere.

## 4. Commit
- Stage only this session's files plus `backlog/` changes; check `git diff --cached --stat`.
- On main/master with real code changes, ask before committing there, or offer a `<task-id>-<slug>` branch.
- Message: `TASK-<n>: <what changed>` (several tasks: list each ID). End with the repo's usual co-author trailer if it uses one.

## 5. Report (short)
- Done this session
- Still in progress, with the next step
- Uncommitted: files deliberately left out, and why
- Anything waiting on the user
