---
type: testing
project: <project-name>
last_verified: YYYY-MM-DD
---
# <Project> — How to run & test

## Run locally
1. Prereqs: <node/python version, docker, …>
2. Install: `<command>`
3. Env: copy `.env.example` → `.env`; values from <secret manager › vault/item>
4. DB: `<start db>` then `<migrate>` then `<seed>`
5. Start: `<command>` → open `<url>`

## Test commands
| What | Command | Notes |
|------|---------|-------|
| Unit | `<cmd>` | |
| Integration | `<cmd>` | needs DB running |
| E2E | `<cmd>` | needs app running |
| Lint / types | `<cmd>` | |
| Evals (AI) | `<cmd>` | |

## Test accounts (names only)
| Role | Login | Password location |
|------|-------|-------------------|

## CI
- Where: <GitHub Actions file>
- Required checks: <…>

## Known flaky / gotchas
- <…> → [[Issues/…]]
