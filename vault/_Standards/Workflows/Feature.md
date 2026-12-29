---
type: workflow
last_verified: 2026-12-05
---
# Workflow: Feature (spec → plan → slices → verify → review → document)

Scale by size (S/M/L in [AI-SDLC](../AI-SDLC.md)). S: steps 1, 5–9 with criteria in the task. `/feature-start` runs steps 1–4; `/feature-done` runs 6–9. Task mechanics (CLI, branch, notes) follow the working agreement.

1. **Orient.** Find or create the Backlog task. Project README, last `Log.md` lines, related feature cards, `Testing.md`. Grep Decisions/Issues/Runbooks.
2. **Specify (in the task).** What and why (user-visible), acceptance criteria as Given/When/Then, non-goals, edge cases, risk tier. Unclear → ask up to 3 pointed questions. L or unclear → Superpowers brainstorming first.
3. **Plan (in the task, `--plan`).** Files/modules to touch, data and API changes, test plan (which level tests which criterion), rollout (flag?) and rollback, observability ("how will we know it's broken?"). L → Superpowers writing-plans; link the plan file from the task.
4. **Gate.** M/L or Med/High risk → show criteria + plan, wait for approval. Change of direction later = update the task first, then the code.
5. **Slice + build.** Order slices so each leaves the app working. Per slice: test from the criteria first (red) → minimal implementation (green) → tidy (refactor) → commit → `--append-notes`. Don't modify agreed tests to get green. Stay inside the plan's scope; ask before adding follow-up tasks.
6. **Verify.** Full test suite, lint, types. Then drive the feature as a user per the card's steps (browser for UI): happy path, one failure path, permissions. Capture commands + results. Med/High → `verifier` subagent repeats it from the card alone.
7. **Review.** Self-review the whole diff; `code-reviewer` subagent with diff + criteria; `security-reviewer` when [Security-and-Permissions](../Security-and-Permissions.md) triggers apply. Resolve blockers.
8. **Document.** Feature card created/updated (reach, test, deps, flags, observability), index row, `Testing.md` / `Data-Model.md` / Decision as triggered, `Log.md` line. Delegate to `vault-keeper`.
9. **Hand over.** Tick acceptance criteria, `--final-summary`, status Done. Final message = Definition of Done checklist with evidence, follow-ups, open risks. Push or PR only if asked ([Git-and-PR](../Git-and-PR.md)).
