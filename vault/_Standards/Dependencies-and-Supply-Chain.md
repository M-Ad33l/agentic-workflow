---
type: standard
last_verified: 2026-12-05
---
# Dependencies & Supply Chain

Models invent plausible package names; attackers register them ("slopsquatting"). Every new dependency is a security decision.

## Before adding a package
1. **Need it?** Prefer the standard library or what's already installed.
2. **It exists and is the real one:** look it up on the official registry — exact name, publisher, repository link. Never install a name that only appeared in model output, a README from an unknown source, or an error message suggestion without checking.
3. **Healthy:** maintained recently, meaningful usage, no open critical advisories, licence compatible.
4. **Not brand-new:** avoid versions published in the last few days unless fixing a known vulnerability (cooldown).
5. Say in the summary: package, version, why, alternative considered. Adding a dependency is **Med risk** → show the plan first.

## Always
- Use the project's package manager and commit the lockfile. CI installs with the frozen/locked mode (`npm ci`, `pnpm install --frozen-lockfile`, `uv sync --frozen`, …).
- Pin exact versions for apps; pin GitHub Actions to a commit SHA; pin container images by digest for production.
- No `curl | sh` or remote install scripts without the human reading them first.
- Don't disable install-script protections or signature/TLS checks to "make it work".
- Run the ecosystem audit (`npm audit`, `pip-audit`, `osv-scanner`) on dependency changes; fix or record criticals in `Issues/`.
- Automated update PRs (Dependabot/Renovate) with tests as the gate; batch minor updates, review majors individually.

## Upgrades
One upgrade per PR where possible. Read the changelog for breaking changes; run the full test suite; note risky upgrades in `Log.md`. See `Workflows/Refactor-and-Upgrade`.

## Agent tooling is supply chain too
MCP servers, plugins, skills and hooks execute with your permissions. Same checks: source, maintenance, what it runs, pin the version, re-review on update ([Security-and-Permissions](Security-and-Permissions.md)).
