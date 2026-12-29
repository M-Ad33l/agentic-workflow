---
type: feature
project: example
status: active
last_verified: 2026-12-28
code_paths: [src/export/csv.ts]
human_locked: false
---
# Feature: CSV export (made-up)

**What it does:** an editor downloads the current table as a CSV file.

## How to reach it
Sign in as `editor@example.test` → Reports → Export.

## How to test
**Automated:** `npm test -- csv-export`
**Manual:**
1. Export a table with 3 rows → the file has a header and 3 rows.
2. Export with a filter on → only the filtered rows are in the file.
**Also check:** a viewer has no Export button and gets 403 from the API; an empty table gives only the header.

## Depends on
- Tables: `reports`, see [[Projects/example/Data-Model|Data model]]
- Permission rules: [[Security-and-Permissions]]

## Gotchas
- Names that start with `=` are escaped, or a spreadsheet runs them as a formula.

## History
- 2026-12-28: row limit added (TASK-7)
