# How I build with agents

This is the Claude Code setup I use for real work: rules, hooks, skills, review agents and the notes they read. It is a cleaned copy. Private projects, clients and credentials are taken out; the hooks and their tests are the ones I run, with paths changed.

The idea in one line: **I own the spec and the merge, agents do the work in between, and anything that must always happen is a check, not a sentence in a prompt.**

## If you have five minutes

1. [hooks/task_gate.py](hooks/task_gate.py): no ticket, no work. Refuses edits, commits, pushes and pull request merges until the ticket is ready. 38 tests.
2. [docs/agent-failures.md](docs/agent-failures.md): where agents failed on my projects, the cause, and what I changed.
3. [agents/code-reviewer.md](agents/code-reviewer.md): a reviewer that starts fresh and has no edit tools.
4. [docs/walkthrough.md](docs/walkthrough.md): one ticket from idea to merge, with the exact commands.

## The loop

```mermaid
flowchart LR
  A[Ticket: criteria, plan, risk] --> B{I approve}
  B --> C[Agent builds in its own worktree]
  C --> D[Tests and real use]
  D --> E[Fresh reviewer]
  E -->|findings| C
  E --> F{I merge}
  F --> G[Notes and rules updated]
  G --> A
```

| Step | Who | What stops it going wrong |
|---|---|---|
| Spec | Agent drafts with `/feature-start`, I edit | It stops before any code and waits for me |
| Build | One agent, one ticket, one worktree | `task_gate.py` refuses work without a started ticket; `brain_hook.py` blocks secrets and asks before destructive commands |
| Verify | `verifier` agent | It gets the feature card and the criteria, not the builder's reasoning |
| Review | `code-reviewer`, plus `security-reviewer` when the change touches auth, input, data or dependencies | No edit tools, so it reports problems instead of quietly fixing them |
| Merge | Me | The gate wants ticked criteria, a test run tied to a commit, and a review unless the risk is low |
| Learn | `vault-keeper` agent and me | Notes change in the same task. A repeated mistake becomes a rule, then a check |

## Several agents at once

I run several sessions in parallel every day, each in its own git worktree. On my main product repo there were about 30 worktrees when I wrote this, and 112 tickets on the board, 65 of them with a review recorded.

What makes that manageable is boring: agents never share files, the board shows what each one is doing, and I don't start more work than I can review that day. More in [docs/parallel-agents.md](docs/parallel-agents.md).

## What is in here

| Path | What it is |
|---|---|
| [global/CLAUDE.md](global/CLAUDE.md) | The working agreement every session loads |
| [global/settings.base.json](global/settings.base.json) | Hooks and permission rules |
| [hooks/](hooks) | Ticket gate, command and file guard, board at session start, reminder at the end |
| [agents/](agents) | Code reviewer, security reviewer, verifier, note keeper |
| [skills/](skills) | `/bootstrap-project`, `/feature-start`, `/feature-done`, `/factory-run`, `/handoff`, `/status` |
| [vault/_Standards/](vault/_Standards/_Index.md) | How work is done well. An index sends the agent to the two to four notes it needs |
| [vault/Projects/example/](vault/Projects/example/README.md) | Made-up project showing the notes agents read and update |
| [tests/](tests) | 62 tests for the two hooks that can block work |

## Choices I would defend

- **Hooks over prompts.** Rules in `CLAUDE.md` are advice. If breaking one is expensive, it becomes a hook with tests.
- **Plain files.** Tickets, plans and notes are Markdown in git. Any agent can read them and I can see every change.
- **Little context.** Sessions start with short rules and a pointer. Standards are read when needed, never all at once.
- **Refusals that teach.** When the gate says no, it prints the exact command that fixes the problem.
- **Trust is earned per area.** Schema, auth, payments, secrets and infrastructure always need my OK.

## What it does not do

- The gate checks that criteria, tests and a review are *recorded*. It cannot tell whether they are *true*. That is what the reviewer and I are for.
- It checks merges made through a pull request. A local `git merge` is not checked, but pushing the result to main is refused.
- The guard hook is a seatbelt, not a security boundary. It reads shell commands as text, and a script can hide things from it. Unattended runs need a sandbox.
- `/factory-run` takes one approved ticket to a reviewed branch alone. My default is still to direct each task and review as it goes. The [checklist](vault/_Standards/Workflows/Software-Factory.md) says what a repo needs before it runs unattended.
- It is built around Claude Code and [Backlog.md](https://github.com/MrLesk/Backlog.md). The ideas move to other tools; the hooks do not.

## Try it

Read `hooks/` first, because hooks run with your permissions. Then:

```bash
git clone https://github.com/M-Ad33l/agentic-workflow.git && cd agentic-workflow
python3 tests/test_task_gate.py && python3 tests/test_brain_hook.py
./install.sh
```

The installer links files into `~/.claude`, backs up `settings.json` before changing it, and skips anything of yours that already exists. To undo it, remove those links and restore the backup.

Some skills I use come from other people. They are listed in [docs/credits.md](docs/credits.md), not copied here.

Related: [guarded-analytics-agent](https://github.com/M-Ad33l/guarded-analytics-agent), a text-to-SQL agent with guardrails in code and evals in CI.
