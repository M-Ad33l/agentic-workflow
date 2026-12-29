# Everything in the setup

Every part of my local setup, and where it is in this repo.

## Runs by itself

| When | What happens | Here |
|---|---|---|
| Session starts | Shows the ticket board | [hooks/session_start.py](../hooks/session_start.py) |
| Session starts | Points to the project's notes and shows the last log lines | [hooks/brain_hook.py](../hooks/brain_hook.py) |
| Before an edit, commit, push or PR | Ticket gate | [hooks/task_gate.py](../hooks/task_gate.py) |
| Before a command or file write | Guard for secrets, destructive commands and protected files | [hooks/brain_hook.py](../hooks/brain_hook.py) |
| Before a commit or push outside Claude Code | The same ticket gate as git hooks | [templates/githooks/](../templates/githooks) |
| Agent finishes a reply | Asks once if code changed but the ticket or the notes did not | [hooks/stop_check.py](../hooks/stop_check.py), [hooks/brain_hook.py](../hooks/brain_hook.py) |
| Always visible | Status line: model, branch, active ticket | [hooks/statusline.py](../hooks/statusline.py) |
| Every 2 minutes | Vault to OpenMemory sync | [openmemory-sync.py](../vault/_System/tools/openmemory-sync.py) |
| Every 3 hours | An agent that checks another scheduled job | [Generalised prompt](../examples/scheduled-doctor.md) |
| Agent finishes or needs me | Speaks a notification aloud | Left out: a small personal script |

## I start it

| Command | What it does |
|---|---|
| [`/bootstrap-project`](../skills/bootstrap-project/SKILL.md) | Sets up a repo and lists what is built and what is not |
| [`/feature-start`](../skills/feature-start/SKILL.md) | Writes the spec and plan, then stops for my OK |
| [`/feature-done`](../skills/feature-done/SKILL.md) | Verify, review, update notes, report |
| [`/factory-run`](../skills/factory-run/SKILL.md) | Takes one approved ticket to a reviewed branch alone |
| [`/handoff`](../skills/handoff/SKILL.md) | Leaves the work so the next session can continue |
| [`/status`](../skills/status/SKILL.md) | What is in progress, here or in every repo |
| [`/vault-onboard`](../skills/vault-onboard/SKILL.md) | Writes the first notes for a project |
| [`/vault-audit`](../skills/vault-audit/SKILL.md) | Finds stale and broken notes |

[`vault-brain`](../skills/vault-brain/SKILL.md) is a skill the agent loads itself, at the start and end of a task.

## Agents with one job

[code-reviewer](../agents/code-reviewer.md), [security-reviewer](../agents/security-reviewer.md), [verifier](../agents/verifier.md) and [vault-keeper](../agents/vault-keeper.md).

## Knowledge

| Part | Here |
|---|---|
| Rules every session loads | [global/CLAUDE.md](../global/CLAUDE.md), [global/rules/agent-brain.md](../global/rules/agent-brain.md) |
| Standards, workflows, templates | [vault/](../vault/000-Home.md) |
| Notes about real projects | Left out: private. The [example project](../vault/Projects/example/README.md) shows the shape |
| OpenMemory server, sync and search test | [vault/_System/tools/](../vault/_System/tools) |
| Claude Code's own memory for each repo | Left out: private. `/vault-audit` moves lasting facts from it into the vault |

## Connected tools

| Tool | Used for |
|---|---|
| [Backlog.md](https://github.com/MrLesk/Backlog.md) | The ticket board, as Markdown in each repo |
| Obsidian, through [mcp-obsidian](../bin/mcp-obsidian) | The vault, while Obsidian is open |
| Context7 | Current library docs, so agents don't rely on old memory |
| Language servers for TypeScript, Python and Swift | Real definitions and references instead of text search |
| Superpowers | Test-first and verification skills |
| claude-md-management | Keeps each repo's `CLAUDE.md` current |
| Others by stack | [catalog/connectors.md](../catalog/connectors.md) |

Skills from other people are credited in [credits.md](credits.md). Connectors for work and a few personal apps are left out.
