---
type: standard
last_verified: 2026-12-05
---
# Context Budget (don't flood the agent)

Context is a finite attention budget; recall degrades as it fills ("context rot"). Goal: the smallest set of high-signal tokens for the task, fetched just in time.

## Layers (what loads when)
| Layer | Loaded | Budget |
|---|---|---|
| Working agreement + `~/.claude/rules/` + repo `CLAUDE.md` | Every session | Short; pointers and non-negotiables only (repo file < ~150 lines) |
| Board + vault pointer (SessionStart hooks) | Every session | A few lines each |
| Skill / subagent descriptions | Every session (1 line each) | Keep descriptions specific |
| Router `_Standards/_Index.md` | Start of project work | ~60 lines |
| Standards + workflow | On demand via router | ≤ 150 lines each; 2–4 per task |
| Project README, feature cards | On demand | Cards ≤ 80 lines; only those touched |
| Decisions / Issues / Runbooks / Archive | Search hits only | — |

## Hard rules
- Search before reading (grep / vault search), then read the matching section.
- Never bulk-read a folder "to get familiar". Never read `_Archive/` unless asked.
- One project per session; one task per session where practical. New task → fresh session.
- Big outputs (logs, test runs, diffs): tail / grep for errors; don't dump.
- Broad exploration or vault updates → subagent; keep only its conclusion.
- Past ~70% context or drifting → `/handoff` (notes and next step go into the Backlog task), then start fresh.
- Don't re-read unchanged files.

## Note design (so loading stays cheap)
- Index notes: tables of one-liners + links. No content.
- One question per note; split when over the limits.
- Most-used info first ("How to test" near the top of a card).
- Narrow, rarely needed procedures → a **skill** (only its description loads) — not CLAUDE.md.
- Rules that must hold 100% → a hook or CI check, not prose (prose costs tokens every session and is still advisory).
