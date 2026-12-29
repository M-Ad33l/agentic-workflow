# One ticket, start to finish

The ticket here is made up. The commands and the refusals are what you get.

![Eight steps from idea to merge](images/ticket-lifecycle.svg)

## 1. Spec first

```text
/feature-start editors can export the current table as CSV
```

The agent finds or creates a ticket, reads the project's notes, and writes acceptance criteria and a plan into it. Then it stops. I read the criteria, cut what I don't want and answer its questions. This is the cheapest place to be wrong.

```markdown
## Acceptance Criteria
- [ ] #1 Given a filtered table, when an editor exports it, then only the filtered rows are in the file
- [ ] #2 Given a viewer, when they call the export API, then they get 403
- [ ] #3 Given a name that starts with "=", then it is escaped in the file

Risk: medium
```

## 2. Build, in its own worktree

```bash
git worktree add ../export-csv -b task-42-export-csv
```

The branch name ties the work to the ticket. If the agent starts too early, the gate refuses and says how to fix it:

```text
Cannot edit files yet. TASK-42 has no plan. Add it: backlog task edit TASK-42 --plan "...".
```

The agent works in small slices: a failing test from the criteria, the smallest change that passes, a commit, a note in the ticket.

## 3. Verify, then review

```text
/feature-done
```

1. It runs all tests, lint and types.
2. For medium and high risk, the `verifier` agent uses the feature the way a person would, from the feature card alone.
3. The `code-reviewer` agent gets the diff and the criteria. It does not get the builder's opinion of its own work.
4. The `security-reviewer` joins here, because an export API is a permission question.

Findings go back to the builder. The results go into the ticket:

```text
Tests: npm test, all pass at 3f2a91c
Review: fresh code-reviewer, 1 should-fix (missing test for the empty table), fixed in 3f2a91c
```

## 4. Merge

I read the diff with the review next to it, and I merge. The gate checks once more: criteria ticked, tests recorded at a commit with no code changed since, a review recorded unless the risk is low.

```text
Cannot merge yet. Code changed after TASK-42's tests ran at 3f2a91c. Run them on the latest commit, then: ...
```

## 5. Leave it better

The `vault-keeper` agent updates the [feature card](../vault/Projects/example/Features/csv-export.md) and adds one line to the log. The next agent that touches this feature knows how to reach it and test it without working it out again.
