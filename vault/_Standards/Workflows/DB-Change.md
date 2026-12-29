---
type: workflow
last_verified: 2026-12-05
---
# Workflow: DB Change (always High risk)

Rules: [Database](../Database.md). Nothing here runs against a non-local database without explicit human OK.

1. **Orient.** `Data-Model.md` (tables, open contract steps), the schema source of truth, how migrations are created in this project (`Testing.md`).
2. **Design.** Describe the change; classify: *additive* (new table/nullable column/index) or *breaking* (rename, drop, type change, NOT NULL on existing data, constraint on existing data).
3. **Plan.** Breaking → expand/contract phases, each a separate release: expand → dual-write → backfill → switch reads → contract. Include lock impact for large tables, backfill batching, rollback/roll-forward per phase. **Show the plan and wait for approval.**
4. **Write the migration** with the project's tool. Read the generated SQL line by line (watch for drops emitted for renames).
5. **Rehearse** on a throwaway/local DB: apply from a clean state and from the current state; run tests; run the previous app version against the new schema; try the rollback.
6. **Update code** (data-access layer, types, validation) and tests in the same slice as the expand step.
7. **Review.** `code-reviewer` on migration + code; migration linter if configured.
8. **Document.** `Data-Model.md`: tables, migration log row, **Open contract steps** with the condition to proceed. `Log.md` line. Decision note if the model shape changed meaningfully.
9. **Apply to shared envs** only by the human or with explicit approval per environment. Afterwards verify: migration recorded, app healthy, error tracker quiet.
10. **Contract later.** Before dropping anything: confirm no readers (code search, query logs), take a backup/snapshot, get approval, then tick it off in `Data-Model.md`.
