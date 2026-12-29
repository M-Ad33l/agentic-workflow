---
type: standard
last_verified: 2026-12-05
---
# Database Standard (risk: HIGH by default)

Schema and data changes are the riskiest edits an agent makes. Any AI-written migration is a **draft** until a human approves it. Procedure: [DB-Change](Workflows/DB-Change.md).

## Access
- Agents never hold production write credentials. Work on local / dev / branch databases.
- Shared environments: read-only role for inspection. Production data is never copied locally without anonymisation.
- **Explicit human OK required for:** `DROP`, `TRUNCATE`, `DELETE`/`UPDATE` without a tight `WHERE`, type changes, renames, any `reset` / `--force-reset` / `--accept-data-loss` command, anything against a non-local database.

## Migrations
1. Only through the project's migration tool. No hand-run DDL on shared databases.
2. **Never edit a migration that has been applied anywhere** — add a new one.
3. **Expand → migrate → contract** for breaking changes: add new shape → dual-write → backfill in batches → switch reads → drop the old shape in a *later* release, after confirming nothing reads it.
4. Rehearse on a throwaway DB/branch: apply, run tests, and run the **previous app version against the new schema**.
5. Large tables (Postgres): `CREATE INDEX CONCURRENTLY`, `lock_timeout`, `NOT VALID` then `VALIDATE` for constraints, batched backfills outside the migration transaction.
6. Every migration has a rollback or documented roll-forward plan. One logical change per migration.
7. Generated SQL is read line by line before applying (ORM diff tools happily emit drops for renames).

## Schema design
- Primary keys on every table; foreign keys + explicit `ON DELETE`; `NOT NULL` and `CHECK` where the domain demands; `timestamptz` for times; money as integer minor units or `numeric`.
- Index every foreign key and every column used for filtering/sorting on hot paths; unique constraints for business identity.
- Soft delete, multi-tenancy and audit columns follow the project's existing pattern — check `Data-Model.md`.

## Queries and data-access code
- Parameterised queries only. Never build SQL by string concatenation.
- One data-access layer (repository/service); no queries from UI components or handlers that bypass it (`Architecture-and-API`).
- Avoid N+1; paginate lists (keyset for large tables); select only needed columns; check `EXPLAIN` on hot paths.
- Multi-step writes in one transaction; external calls outside transactions; idempotency keys for retried writes.
- Authorisation server-side on every query path; row-level security where the platform supports it (e.g. Supabase) — RLS on by default for new tables.
- PII flagged in `Data-Model.md`; no PII or full rows in logs.

## Vault updates (required)
`Projects/<p>/Data-Model.md`: table summary, migration log row, **Open contract steps** for unfinished expand/contract work.

## Enforcement > instructions
CI migration linter (squawk / Atlas lint), permission deny/ask rules for reset/drop commands, the `brain_hook` Bash guard, and restricted DB roles.
