---
name: status
description: Show what is built, in progress and not built, for this repo or every repo under ~/Projects. Use when the user runs /status or /status all, or asks what's in progress, what's left, what's not built yet, or what to work on next.
---

# Status

- This repo: run `~/.claude/workflow/bin/workflow-status`.
- All repos (argument `all`, or the user asks across projects): run `~/.claude/workflow/bin/workflow-status --all`.

Then answer in a few lines, not a dump:
1. What's in progress, and whether any of it looks stale (in progress but no related commits or uncommitted changes).
2. The next 3 most valuable To Do items, and why.
3. Anything that needs attention: lots of uncommitted changes, repos not set up, tasks labelled `needs-triage`.

Show the script's table as is when the user asked for everything. Don't change any task from this skill.
