---
type: workflow
last_verified: 2026-12-05
---
# Workflow: Project Onboarding (knowledge notes for a project)

Use when `Projects/<project>/` is missing or has only a README. `/vault-onboard` runs this. It is the knowledge half; `/bootstrap-project` is the repo half (board, repo `CLAUDE.md`) and comes first. Output is a **draft** for the human to review.

1. **Locate.** Project in `Projects/_Index.md`? If not: copy `_Templates/Project-README.md` to `Projects/<name>/README.md`, add the index row, add a line to `_System/OpenMemory-Seed.md`. Name the folder like the repo folder.
2. **Link repo ↔ vault.** Same name → nothing to do. Different name → add `Vault-Project: <name>` to the repo's `CLAUDE.md`.
3. **Survey the code** (use a subagent for breadth): stack, entry points, package scripts, CI config, env var *names*, migration tool, routes/screens, feature flags, AI/model usage. Start from the repo's `CLAUDE.md` and the board; don't re-derive what they already say.
4. **Testing.md.** Fill from `_Templates/Project-Testing`. **Run every command you write down** (install, start, tests, lint). Mark anything not run as Unverified.
5. **Features.** List user-facing features from routes/screens/navigation and Done tasks. For each: a card from `_Templates/Feature` with How to reach + How to test. Verify the top 3–5 by actually exercising them; the rest `status: active` + Unverified callout. Build `Features/_Index.md`.
6. **Data-Model.md** if there is a database: tables one line each (from the schema), migration tool, recent migrations.
7. **Decisions.** Don't copy the repo's backlog decisions. Add a vault Decision only for something worth finding from outside the repo.
8. **Log.md.** Start it with one onboarding line.
9. **Report.** What was created, what was verified vs unverified, questions for the human. Then run `vault-lint.py`.

Never copy secrets or `.env` values. Never mark `last_verified` on things you did not run. Leave existing notes (README, Decisions, Issues, Runbooks) as they are unless a fact in them is wrong.
