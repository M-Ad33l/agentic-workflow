---
type: feature
project: <project-name>
status: active   # active | beta | deprecated | removed
last_verified: YYYY-MM-DD
code_paths: []   # e.g. [src/app/billing/page.tsx, src/server/billing.ts]
flags: []
human_locked: false
---
# Feature: <Name>

**What it does:** <1–2 lines, user-visible behaviour>

## How to reach it
- Env: local `http://localhost:<port>` | staging `<url>`
- Path: <route / screen → menu → button>
- Needs: role `<role>`, flag `<flag>=on`, seed `<command>`, test account `<name>` (password: <secret manager › item>)

## How to test
**Automated:** `<exact command>`
**Manual / E2E:**
1. <step> → expect <result>
2. <step> → expect <result>
**Also check:** <empty state · permission denied · error path>

## Depends on
- Services / APIs: <…>
- Env vars (names only): <…>
- Tables: <…> (see [[Data-Model]])

## How we know it's broken
<log event / metric / alert / error-tracker tag>

## AI (delete if not an AI feature)
- Model: `<model id>` · Prompt: `<path>` v<n>
- Evals: `<command>` → last result <pass %> on YYYY-MM-DD · Budgets: <latency> / <cost per request>
- Known failure modes: <…>

## Gotchas
- <non-obvious thing that wasted time before>

## History
- YYYY-MM-DD — created — <task ID / commit>
