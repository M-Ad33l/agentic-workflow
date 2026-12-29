# How the work gets checked

"The agent said it's done" is not evidence. These layers are.

![Seven layers of validation](images/validation-layers.svg)

| Layer | Catches | Can't see |
|---|---|---|
| 1. Permission rules | Reading secret files, force pushes, deploys without asking | A command written in a way the rule doesn't match |
| 2. Command and file guard | Keys in commands or files, `DROP TABLE`, deleting the home folder, `--no-verify`, edits to protected tests | What a script does once it runs |
| 3. Ticket gate | Work without a ticket, merging without evidence | Whether the evidence is true |
| 4. Tests and CI | Broken behaviour someone thought to test | Behaviour nobody tested |
| 5. Verifier | A feature that passes its tests but doesn't work for a person | Problems outside the criteria |
| 6. Reviewers | Missing permission checks, weak tests, invented APIs, scope creep | Whether we should build it at all |
| 7. Me | Work that is correct but not what we need | Details I miss, which is why there are six others |

## The gate in detail

![Questions the ticket gate asks and the refusals it prints](images/ticket-gate.svg)

Tests are tied to a commit. If code changes after the recorded run, the merge is refused until they run again. That closes the common gap where the tests passed on yesterday's version.

## Reviewers that can't be nice

- They get the diff and the acceptance criteria. They don't get the builder's explanation, because a good explanation makes bad code look fine.
- They have no edit tools. A reviewer that can fix things stops reporting them.
- Every finding needs a file, a line and an example that fails. "Consider improving error handling" doesn't count.
- They end with what they did not check.

## Checking the checkers

- The two hooks that can block work have 62 tests, and CI runs them on every push.
- Checks that fail quietly are treated as bugs. [Two cases](agent-failures.md#2-the-gate-itself-had-holes).
- In unattended runs, "ask a person" becomes "no", because nobody is there.

## Checking the notes

Agents trust the notes, so wrong notes spread. [vault-lint.py](../vault/_System/tools/vault-lint.py) reports notes nobody has re-checked in 90 days, broken links, features without a card, misplaced files, and anything that looks like a secret. CI runs it on the vault in this repo.

On my own vault it currently lists 68 notes that need a fresh check. I would rather see that number than not know it.

## Checking AI features

When the product itself uses a model, tests aren't enough. The [AI feature workflow](../vault/_Standards/Workflows/AI-Feature.md) starts with 20 to 50 example cases before any prompt is written, and every failure in production becomes a new case. I use the same idea for my own [memory search](vault-and-memory.md#making-the-search-good).
