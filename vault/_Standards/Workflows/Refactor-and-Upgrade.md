---
type: workflow
last_verified: 2026-12-05
---
# Workflow: Refactor & Dependency/Framework Upgrade

Goal: change structure or versions **without changing behaviour**. Never mix with feature work.

1. **Orient + scope.** State exactly what changes and what must not. Check tests cover the area; thin coverage → add characterisation tests first (their own commit).
2. **Checkpoint.** Known-good commit/stash before starting.
3. **Upgrades:** read the changelog/migration guide for every major version crossed (Context7 or the official docs — don't rely on memory of old APIs). One dependency per change where practical. Checks in [[Dependencies-and-Supply-Chain]].
4. **Small mechanical steps.** Each step keeps tests green. Automated codemods/renames go in separate commits from hand edits.
5. **Verify.** Full suite, lint, types, build; run the app and exercise the affected features from their cards. Compare bundle size / performance if relevant.
6. **Review.** Diff should show no behaviour change; anything that does is called out explicitly.
7. **Document.** `Testing.md` if commands or versions changed; affected cards' `last_verified`; Decision for notable structural changes; `Log.md` line.

Large refactors: plan the sequence, get approval, land in several small PRs; consider a worktree-isolated session.
