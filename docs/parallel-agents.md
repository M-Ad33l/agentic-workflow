# Running several agents at once

Starting five agents is easy. Reviewing five agents is the job.

![Four agents in separate worktrees feeding one review queue](images/parallel-agents.svg)

## Rules I keep

- **One ticket, one branch, one worktree, one agent.** No two agents share a folder.
- **No overlapping files.** If two tickets touch the same files, one waits.
- **Small tickets.** I aim for a diff I can review in about 15 minutes.
- **The board is the shared memory.** An agent writes its state and next step into its ticket, so any session can pick it up.
- **Builder, reviewer and verifier are different sessions.** An agent that wrote the code is a poor judge of it.
- **Stop instead of improvising.** Two failed attempts, unclear criteria, or a refused command means stop and report.

## Seeing what is going on

`/status all` shows what is in progress across every repo and what looks stale. A blocked ticket says what it is waiting for, so it can be unblocked with one decision.

## Agents that run without me

Scheduled agents get less freedom, not more:

- A written list of what they may do, and a written list of what they may never do.
- A limit on retries and on how many items they touch per run.
- "When in doubt, report" as the default.
- A second agent that checks the first one. Here is [a prompt for it](../examples/scheduled-doctor.md).

With `BRAIN_FACTORY=1` the guard hook turns every "ask a person" into a refusal, because nobody is there to answer.

## What limits it

My review time. If tickets wait for review, starting another agent makes things slower.
