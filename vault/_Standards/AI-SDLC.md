---
type: standard
last_verified: 2026-12-05
---
# AI-Assisted SDLC (the spine)

Principle: AI amplifies whatever process exists. Small batches, fast feedback, strong tests and current docs make it an accelerator; without them it produces instability faster.

Every task walks these phases. Small tasks compress them; none may skip **Verify** or **Document**. Detailed steps live in the matching `Workflows/` note. Task mechanics (Backlog.md board, branch names, handoff) follow the working agreement in `~/.claude/CLAUDE.md`; this note adds the quality bar.

## 0. Orient (≤ 5 reads)
The board (printed at session start) → project `README.md` → last lines of `Log.md` → relevant `Features/<x>.md` → `Testing.md` if you will run anything. Grep `Decisions/`, `Issues/`, `Runbooks/` for task keywords; read hits only. Restate the goal in 2–4 lines before non-trivial changes.

## 1. Specify + classify
The spec lives in the Backlog task: description (what and why), acceptance criteria, then the plan (`--plan`).
| Size | Meaning | Spec |
|---|---|---|
| S | One area, < ~100 changed lines, obvious behaviour | Acceptance criteria in the task (or in chat if too small for a task) |
| M | Several files, new behaviour, API or UI flow | Task with Given/When/Then criteria + plan; user confirms |
| L | Multi-session, cross-cutting, or any High risk | Superpowers brainstorming → writing-plans; plan file linked from the task; user approves |

| Risk | Examples | Gate |
|---|---|---|
| Low | Copy, styling, isolated fix, tests, docs | Proceed |
| Med | New feature, API change, new dependency, config | Plan shown before coding |
| High | DB schema/data, auth/permissions, payments, secrets, infra/CI, deletes, prod, anything irreversible | Written plan + **explicit human OK** before executing |
Ambiguity → ask up to 3 pointed questions, then proceed on stated assumptions. Never contradict an accepted Decision silently; propose a new one.

## 2. Plan
Files to touch, data changes, test plan, rollout/rollback, slices. Each slice is independently testable and leaves the app working.

## 3. Build (small batches)
Smallest diff per slice; follow existing conventions; commit per green slice ([Git-and-PR](Git-and-PR.md)). No drive-by refactors or unrelated fixes — ask before creating follow-up tasks; record a found bug in `Issues/`.

## 4. Verify (evidence, not belief)
Run tests and the feature itself per [Testing](Testing.md) and the feature card. Report commands + results. Could not run something → say so plainly.

## 5. Review
Self-review the full diff, then a **fresh-context** review ([Code-Review](Code-Review.md)) for Med/High. Security pass for anything touching input, auth, data, deps.

## 6. Document — Definition of Done
Apply the trigger table in [Knowledge-Maintenance](Knowledge-Maintenance.md). Not done until affected vault notes are updated, or you state why none are.

## 7. Release
CI green; migrations per [Database](Database.md); rollback known (`Workflows/Release`). Never push, merge, deploy or force-push without explicit instruction.

## 8. Operate + learn
Bugs → `Issues/`. Incidents → `Workflows/Incident`. Repeated agent mistake → add one rule in the most specific place; second repeat → enforce it with a hook/CI check ([Agent-Operations](Agent-Operations.md)).

## Definition of Done (adds to the task's own Definition of Done)
- [ ] Acceptance criteria met, with evidence (commands + results)
- [ ] Tests added/updated; nothing skipped or weakened
- [ ] Diff self-reviewed; reviewer findings resolved or listed
- [ ] No secrets, debug code or stray files
- [ ] Vault updated (list notes) or "none needed because …"
- [ ] Task notes and final summary written; open risks / follow-ups listed
