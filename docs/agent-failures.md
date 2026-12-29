# Where agents failed, and what I changed

My rule: fix a mistake once and move on. If it happens twice, write one specific rule. If it still happens, or it is expensive, make it a check. These are real cases.

## 1. Agents skipped the workflow

**What happened.** I had a written workflow: find the ticket, write criteria, plan, then code. On my main project it was not being followed, and pull requests were merged with no ticket.

**Cause.** Two causes, and neither was the model. The ticket board was not in git and the repo had no `CLAUDE.md`, so a cloud session or a fresh clone could not see the rules at all. And nothing noticed when they were skipped.

**Fix.** The board and the rules went into the repo. Then I had [task_gate.py](../hooks/task_gate.py) built. It refuses edits, commits, pushes and pull requests unless the branch belongs to a started ticket with acceptance criteria, a plan and a risk level. Ticket files can always be written, so an agent can fix the problem itself.

**Checked by** trying to skip it: real Claude Code sessions in fresh clones had their edit, commit and push refused.

## 2. The gate itself had holes

A check that agents run into all day gets tested in ways you didn't plan. A separate reviewer agent read the first version four times before approving it. Then using it turned up more:

| Hole | Why it mattered | Now |
|---|---|---|
| A command it could not parse, such as an unclosed quote, was judged only by the current branch | A push to main inside that command was not refused by this hook | It is refused, with a test that failed first |
| An unknown mode exited 0 without a word | Silence looked like "allowed" | It prints an error and exits non-zero |
| A branch with several tickets could merge when one was ready | Unfinished work could go out with finished work | Every open ticket on the branch must be ready |
| A note that only mentioned a branch was unclear | The gate had to guess | Unclear links are refused at merge, with the line to add |

Reviews of these fixes found four more important problems and seven minor ones. All were fixed, though the reviewer did not re-read the very last changes. The hook has 38 tests now.

**Lesson.** A guard that fails quietly is worse than none, because you stop looking.

## 3. A memory tool rewrote my notes

**What happened.** I tried a memory server that indexes Markdown notes. It wrote its own metadata into every note it touched, all 36 of them, and had no setting to turn that off.

**Fix.** I restored the notes and dropped the server. The notes are plain files that agents read directly. The rules now say never to bulk-rewrite them or add front matter to a note that had none.

**Lesson.** Try a tool on a copy first, and prefer one source of truth over two that sync.

## 4. Memory search failed on questions nobody typed

**What happened.** Memory search did well on my test questions, then missed a real one in Claude Desktop.

**Cause.** The app didn't send my question. It sent its own short version, and I had only tested full sentences.

**Fix.** I tested with the kind of queries apps send, changed the tool's description so the app passes the question as asked, and kept two sets of queries back to check I wasn't fooling myself. [The numbers.](vault-and-memory.md#making-the-search-good)

**Lesson.** Test what the agent really sends, not what you think it sends.

## 5. A login problem looked like a job problem (still open)

**What happened.** I have a job that starts agents every hour without me. The agent's login expired. Each run ended in under a second with no output, the script counted that as a failed attempt, and good jobs used up all their retries.

**What worked.** A second scheduled agent checks the first one. It noticed that the login was the real cause, saw that resetting the jobs would only waste them again, and told me instead. See [the prompt](../examples/scheduled-doctor.md).

**Still to do.** Check the login before starting, and don't count an attempt that never really ran.
