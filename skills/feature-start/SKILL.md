---
name: feature-start
description: Start a feature or sizeable change the vault-aware way - find or create the Backlog task, load the project's knowledge and the matching standards, write criteria and a plan into the task, then stop for approval before any code.
argument-hint: [task id or what to build]
disable-model-invocation: true
---
Start work on: $ARGUMENTS

Follow `~/.claude/workflow/vault/_Standards/Workflows/Feature.md` steps 1–4; task mechanics per the working agreement:
1. **Task.** Find it (`backlog search "…" --plain`) or create it. Run `backlog instructions overview` first if you haven't this session.
2. **Orient** from the vault (router → AI-SDLC → project README → related feature cards → Testing.md).
3. **Size and risk.** S/M/L and Low/Med/High per `AI-SDLC.md`. L or unclear → use the Superpowers brainstorming skill before writing criteria.
4. **Spec in the task:** why, behaviour, acceptance criteria (Given/When/Then), non-goals, edge cases. Ask me at most 3 pointed questions if something material is ambiguous.
5. **Plan in the task (`--plan`):** files to touch, data/API changes, test plan mapped to criteria, rollout/rollback, observability, ordered slices. L → Superpowers writing-plans, with the plan file linked from the task.
6. **Stop.** Show criteria + plan and wait for my approval. Do not write code in this turn.
