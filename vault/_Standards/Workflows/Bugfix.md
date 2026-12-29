---
type: workflow
last_verified: 2026-12-05
---
# Workflow: Bugfix

1. **Orient.** Feature card + `Issues/` for the area; check `Log.md` and recent Done tasks for changes there (most bugs are recent changes).
2. **Reproduce.** Get a reliable reproduction using the card's "How to reach". Can't reproduce → gather evidence (logs, error tracker, inputs); don't guess-fix.
3. **Failing test.** Write a test that captures the bug and fails for the right reason. If truly untestable automatically, write exact manual steps on the card.
4. **Root cause.** Find why, not just where. State the cause in one sentence before fixing. Check for the same flaw elsewhere (grep the pattern).
5. **Fix.** Smallest change that removes the cause. No refactors or unrelated cleanups in the same change.
6. **Verify.** New test passes; full suite passes; reproduce steps now succeed; nothing adjacent broke.
7. **Review.** Self-review; fresh-context review if Med/High risk or the fix touches auth, data or money.
8. **Document.** Issue note (if one exists) → fixed, with cause + fix; card "Gotchas" if it's a trap others will hit; `Log.md` line. Recurring class of bug → propose a rule or check ([Agent-Operations](../Agent-Operations.md) rule lifecycle).

Two failed fix attempts → stop, restate what is known/unknown, pick a different hypothesis or ask.
