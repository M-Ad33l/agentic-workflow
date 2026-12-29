# How I build with agents

This is the setup I use for real work: Claude Code with my own hooks, skills and review agents, an Obsidian vault that agents read and update, and a local memory server so chat apps can find the same knowledge. It is a cleaned copy. Private projects, clients and credentials are taken out; the hooks and their tests are the ones I run, with paths changed.

The idea in one line: **I own the spec and the merge, agents do the work in between, and anything that must always happen is a check, not a sentence in a prompt.**

![Map of the whole setup](docs/images/system-map.svg)

## If you have five minutes

1. [hooks/task_gate.py](hooks/task_gate.py): no ticket, no work. Refuses edits, commits, pushes and pull request merges until the ticket is ready. 38 tests.
2. [docs/agent-failures.md](docs/agent-failures.md): where agents failed on my projects, the cause, and what I changed.
3. [agents/code-reviewer.md](agents/code-reviewer.md): a reviewer that starts fresh and has no edit tools.
4. [docs/vault-and-memory.md](docs/vault-and-memory.md): how agents remember, and how I measured the search with 451 questions.

Then: [one ticket from idea to merge](docs/walkthrough.md), and [how the work gets checked](docs/validation.md).

## The loop

![Eight steps from idea to merge](docs/images/ticket-lifecycle.svg)

| Step | Who | What stops it going wrong |
|---|---|---|
| Spec | Agent drafts with `/feature-start`, I edit | It stops before any code and waits for me |
| Build | One agent, one ticket, one worktree | `task_gate.py` refuses work without a started ticket; `brain_hook.py` blocks secrets and asks before destructive commands |
| Verify | `verifier` agent | It gets the feature card and the criteria, not the builder's reasoning |
| Review | `code-reviewer`, plus `security-reviewer` when the change touches auth, input, data or dependencies | No edit tools, so it reports problems instead of quietly fixing them |
| Merge | Me | The gate wants ticked criteria, a test run tied to a commit, and a review unless the risk is low |
| Learn | `vault-keeper` agent and me | Notes change in the same task. A repeated mistake becomes a rule, then a check |

## Several agents at once

![Four agents in separate worktrees feeding one review queue](docs/images/parallel-agents.svg)

I run several sessions in parallel every day, each in its own git worktree.

What makes that manageable is boring: agents never share files, the board shows what each one is doing, and I don't start more work than I can review that day. More in [docs/parallel-agents.md](docs/parallel-agents.md).

## Nothing is done because an agent says so

![Seven layers of validation](docs/images/validation-layers.svg)

What each layer catches, and what it can't see: [docs/validation.md](docs/validation.md).

## Agents that remember

![From an Obsidian note to an answer](docs/images/vault-to-memory.svg)

The Obsidian vault holds how work is done and what is true about each project. Agents read two to four notes before they start and update them when they finish. A background job turns the notes into short local memories, so a chat app can answer from the same knowledge and name its source. More in [docs/vault-and-memory.md](docs/vault-and-memory.md).

## What is in here

| Path | What it is |
|---|---|
| [global/CLAUDE.md](global/CLAUDE.md) | The working agreement every session loads |
| [global/rules/agent-brain.md](global/rules/agent-brain.md) | The short rules on top: use the vault, never weaken a test, never work around a guard |
| [global/settings.base.json](global/settings.base.json) | Hooks and permission rules |
| [hooks/](hooks) | Ticket gate, command and file guard, board at session start, reminder at the end |
| [agents/](agents) | Code reviewer, security reviewer, verifier, note keeper |
| [skills/](skills) | `/bootstrap-project`, `/feature-start`, `/feature-done`, `/factory-run`, `/handoff`, `/status`, and three for the vault |
| [vault/](vault/000-Home.md) | Obsidian vault: [standards and workflows](vault/_Standards/_Index.md), templates, [CI templates](vault/_System/ci) |
| [vault/_System/tools/](vault/_System/tools) | Vault checker, and the OpenMemory installer, sync and search test |
| [vault/Projects/example/](vault/Projects/example/README.md) | Made-up project showing the notes agents read and update |
| [catalog/](catalog/connectors.md) | Which connectors a repo gets, read-only by default |
| [templates/githooks/](templates/githooks) | The same ticket gate as plain git hooks, for work outside Claude Code |
| [tests/](tests) | 62 tests for the two hooks that can block work |

The full list, including what I left out and why: [docs/inventory.md](docs/inventory.md).

## Choices I would defend

- **Hooks over prompts.** Rules in `CLAUDE.md` are advice. If breaking one is expensive, it becomes a hook with tests.
- **Measure before keeping.** Memory search has a score. A change that doesn't improve it goes out again.
- **Plain files.** Tickets, plans and notes are Markdown in git. Any agent can read them and I can see every change.
- **Little context.** Sessions start with short rules and a pointer. Standards are read when needed, never all at once.
- **Refusals that teach.** When the gate says no, it prints the exact command that fixes the problem.
- **Trust is earned per area.** Schema, auth, payments, secrets and infrastructure always need my OK.

## What it does not do

- The gate checks that criteria, tests and a review are *recorded*. It cannot tell whether they are *true*. That is what the reviewer and I are for.
- It checks merges made through a pull request. A local `git merge` is not checked, but pushing the result to main is refused.
- The guard hook is a seatbelt, not a security boundary. It reads shell commands as text, and a script can hide things from it. Unattended runs need a sandbox.
- `/factory-run` takes one approved ticket to a reviewed branch alone. My default is still to direct each task and review as it goes. The [checklist](vault/_Standards/Workflows/Software-Factory.md) says what a repo needs before it runs unattended.
- OpenMemory's self-hosted version is archived and gets no more fixes. It is an index I can rebuild, so replacing it later costs me a new writer, not my notes.
- It is built around Claude Code and [Backlog.md](https://github.com/MrLesk/Backlog.md). The ideas move to other tools; the hooks do not.

## Try it

Read `hooks/` first, because hooks run with your permissions. Then:

```bash
git clone https://github.com/M-Ad33l/agentic-workflow.git && cd agentic-workflow
python3 tests/test_task_gate.py && python3 tests/test_brain_hook.py
python3 vault/_System/tools/vault-lint.py
./install.sh
```

The installer links files into `~/.claude`, backs up `settings.json` before changing it, and skips anything of yours that already exists. To undo it, remove those links and restore the backup. OpenMemory is optional and has its own installer.

Some skills I use come from other people. They are listed in [docs/credits.md](docs/credits.md), not copied here.

Related: [guarded-analytics-agent](https://github.com/M-Ad33l/guarded-analytics-agent), a text-to-SQL agent with guardrails in code and evals in CI.
