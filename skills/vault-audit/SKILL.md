---
name: vault-audit
description: Audit the vault for drift - run the linter, reconcile stale feature cards against the code, review auto memory and the OpenMemory seed.
argument-hint: [project name or "all"]
disable-model-invocation: true
---
Audit the vault for: $ARGUMENTS (default: the current repo's vault project).

1. Run `python3 ~/.claude/workflow/vault/_System/tools/vault-lint.py` and read the report.
2. Fix mechanical problems in the project's knowledge notes yourself: broken links, index ↔ card mismatches. Misplaced or stray files: list them and ask me before moving anything.
3. For each **stale** feature card of the project: check `code_paths` still exist and "How to reach / How to test" still match the code; re-run the automated test command. Update the card and bump `last_verified` only for what you actually checked. Mark the rest `> [!warning] Unverified`.
4. `Data-Model.md`: list any **Open contract steps** older than 30 days.
5. Claude Code auto memory for this project (`~/.claude/projects/…/memory/`): anything durable and verified → promote into the right vault note; say what you promoted.
6. Compare `_System/OpenMemory-Seed.md` with OpenMemory (only if its MCP tools are available): add missing pointers, flag memories that contradict the vault. The vault wins.
7. Secret-looking strings: stop and tell me; never print the value.
8. Report: fixed, still stale, needs my decision. Append one line to the project's `Log.md`.
Do not edit `_Standards/` or `_System/`, and do not add frontmatter to notes that have none; list proposed changes instead.
