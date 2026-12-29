---
name: feature-done
description: Close out a task - verify with evidence, get a fresh-context review, update the vault's project knowledge, finish the Backlog task and report against the Definition of Done.
argument-hint: [optional notes]
disable-model-invocation: true
---
Close out the current task. $ARGUMENTS

Follow `~/.claude/workflow/vault/_Standards/Workflows/Feature.md` steps 6–9:
1. **Verify.** Run the full test suite, lint and typecheck. Exercise the feature as a user following its feature card (browser for UI). Record exact commands and results. For Med/High risk, have the `verifier` subagent repeat it from the feature card alone.
2. **Review.** Self-review the whole diff. Run the `code-reviewer` subagent with the diff and the acceptance criteria (not your conclusions). Add `security-reviewer` if the change touches auth, input handling, data access, secrets, dependencies or AI tools. Fix blockers; list anything left.
3. **Document.** Apply `~/.claude/workflow/vault/_Standards/Knowledge-Maintenance.md` via the `vault-keeper` subagent: feature card (reach/test/deps/flags), index, Testing.md, Data-Model.md, one `Log.md` line. Update the repo's `CLAUDE.md` if commands or setup changed.
4. **Finish the task** with the `backlog` CLI: tick the acceptance criteria you verified, `--final-summary`, status Done (leave it In Progress if anything is unverified, and say what).
5. **Report** using the Definition of Done checklist in `AI-SDLC.md`: each item with evidence, vault notes changed, follow-ups, open risks. Do not push, merge or open a PR unless I asked.
