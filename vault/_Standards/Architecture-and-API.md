---
type: standard
last_verified: 2026-12-05
---
# Architecture & API

Project-specific architecture lives in the repo's `CLAUDE.md`, the project README and `Decisions/`. These are defaults when the project says nothing.

## Layers and boundaries
- Dependency direction: UI → API/handlers → domain/services → data access → database/external. Never upward; never skip the data-access layer.
- Business rules live in the domain/service layer — not in UI components, route handlers, or SQL triggers scattered around.
- External services are wrapped in one adapter module each (easy to mock, swap, add timeouts/retries).
- Reuse before writing: search the codebase for an existing helper/component/pattern first. Follow the existing pattern even if you'd design it differently; propose a change as a Decision instead of introducing a second pattern.
- No new framework, state library, ORM, queue or service without a Decision.

## API contracts
- Validate every request at the boundary with a schema; return typed, documented responses.
- Consistent error shape (code, message, details) and correct HTTP status codes; never leak stack traces or internals.
- Authentication and authorisation on every endpoint; deny by default.
- Lists are paginated, filterable server-side, with stable ordering.
- Mutations are idempotent or accept an idempotency key; safe to retry.
- **Backward compatible by default:** add fields, don't rename/remove/change types. Breaking change → version it or expand/contract with a deprecation window, recorded as a Decision.
- Contract (OpenAPI / typed client / shared schema) updated in the same change.

## Error handling
- Fail loudly at boundaries, handle where you can do something useful. No empty `catch`.
- Distinguish expected errors (validation, not found, conflict) from bugs; only the latter page someone.
- User-facing messages are actionable and generic; details go to logs with a correlation id.

## Configuration
- Config from environment; no environment-specific values in code; documented by name in `Testing.md`.
- Feature flags for risky or incomplete work; flags have an owner and a removal date (listed on the feature card).

## Frontend defaults
- Loading, empty and error states for every async view. Accessible by default (semantic HTML, labels, keyboard, contrast). No secrets or authorisation decisions in client code.

## When to write a Decision
New dependency of consequence, new pattern, data model shape, auth model, cross-cutting convention, anything expensive to reverse. About this repo's code → `backlog decision create`; worth finding from other projects → a vault Decision ([[Knowledge-Maintenance]]).
