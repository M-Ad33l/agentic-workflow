---
type: data-model
project: example
last_verified: 2026-12-29
---
# example: data model (made-up)

**DB:** Postgres · **Schema source of truth:** `prisma/schema.prisma`

## Tables
| Table | Purpose | PII? |
|---|---|---|
| reports | One row per saved report | no |
| users | Accounts and roles | yes |

Rules for changing it: [[Database]] and [[Workflows/DB-Change]].
