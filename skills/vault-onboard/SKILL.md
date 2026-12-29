---
name: vault-onboard
description: Create or repair a project's knowledge notes in the vault (Testing, feature cards, Data-Model, Log) from its codebase. The knowledge half of project setup; /bootstrap-project is the repo half.
argument-hint: [project name, default: the repo folder name]
disable-model-invocation: true
---
Onboard this repository's knowledge into the vault as project: $ARGUMENTS

Follow `~/.claude/workflow/vault/_Standards/Workflows/Project-Onboarding.md` step by step. Key rules:
- Start from what exists: the repo's `CLAUDE.md`, the board (Done tasks are the feature list), and the project's current vault notes. Don't re-derive or rewrite them.
- Use a subagent to survey the codebase; keep only its summary.
- Run every command before writing it into `Testing.md`; mark anything not run as Unverified.
- Verify the top 3–5 features by exercising them; the rest get an Unverified callout.
- Env vars and secrets by **name** only. Never open `.env` files.
- New project folder → name it like the repo folder, add the row to `Projects/_Index.md` and a line to `_System/OpenMemory-Seed.md` (ask me first for that last file: it is human-owned).
- Finish with `python3 ~/.claude/workflow/vault/_System/tools/vault-lint.py --project <name>`, then report what was created, what is verified vs unverified, and your questions for me.
