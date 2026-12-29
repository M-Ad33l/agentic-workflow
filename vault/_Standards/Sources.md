---
type: reference
last_verified: 2026-12-05
---
# Sources behind these standards
(Humans: re-check yearly. Agents: don't load this unless asked.)

**Agent mechanics & context**
- Claude Code docs — memory, hooks, permissions, skills, subagents, best practices, sandboxing: https://code.claude.com/docs/en/memory · /hooks · /permissions · /skills · /sub-agents · /best-practices · /sandboxing
- Anthropic — Effective context engineering for AI agents: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Karpathy — LLM Wiki pattern (index, append-only log, lint): https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f
- AGENTS.md guidance (lean, commands + boundaries): https://www.philschmid.de/writing-good-agents

**Process**
- DORA 2025 State of AI-assisted Software Development + AI Capabilities Model (AI as amplifier; small batches, version control, AI-accessible internal data, clear stance): https://dora.dev/dora-report-2025/ · https://dora.dev/research/ai/ai-capabilities-model
- Spec-driven development (GitHub Spec Kit; spec → plan → tasks → implement): https://github.github.com/spec-kit/index.html · critique/scope: https://arxiv.org/html/2602.00180
- TDD in the agent loop (benefits and limits): https://martinfowler.com/articles/exploring-gen-ai/tdd-in-the-agent-loop.html · https://simonwillison.net/guides/agentic-engineering-patterns/red-green-tdd/
- Reviewing AI-generated code (survey of bugs; review practices): https://arxiv.org/pdf/2512.05239 · https://www.coderabbit.ai/guides/code-review-best-practices-for-ai-generated-code

**Security**
- OWASP Top 10 for Agentic Applications 2026: https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/
- OWASP Top 10 for LLM Applications 2025: https://genai.owasp.org/llm-top-10/
- Meta — Agents Rule of Two; Willison — lethal trifecta: https://ai.meta.com/blog/practical-ai-agent-security/ · https://simonwillison.net/2025/Nov/2/new-prompt-injection-papers/
- MCP security best practices; OWASP MCP cheat sheet: https://modelcontextprotocol.io/specification/latest/basic/security_best_practices · https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet
- NIST SP 800-218A (SSDF profile for generative AI): https://csrc.nist.gov/pubs/sp/800/218/a/final
- Slopsquatting: https://www.techtarget.com/news/Slopsquatting-explained-When-AI-code-turns-malicious · https://snyk.io/articles/slopsquatting-mitigation-strategies/

**Data, AI services, operations**
- Agent-safe migrations: https://encore.dev/articles/ai-agent-database-migrations · https://www.prisma.io/blog/stop-your-ai-agent-dropping-your-database · https://atlasgo.io/use-cases/ai-safe-migrations
- Anthropic — Demystifying evals for AI agents: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- OpenTelemetry GenAI semantic conventions: https://opentelemetry.io/docs/specs/semconv/gen-ai/

**Software factory / harness engineering**
- OpenAI — Harness engineering (short AGENTS.md as a map; docs as system of record; mechanical checks on docs): https://openai.com/index/harness-engineering/
- StrongDM software factory (scenarios as holdouts, digital twins) and commentary: https://factory.strongdm.ai/ · https://simonwillison.net/2026/Feb/7/software-factory/ · critique: https://law.stanford.edu/2026/02/08/built-by-agents-tested-by-agents-trusted-by-whom/
- Operating-model overviews (spec in, verified change out; humans own specs and merges; label/state queues; risk-gated review): https://www.augmentcode.com/guides/what-is-a-software-factory · https://docs.warp.dev/guides/agent-workflows/set-up-a-software-factory · https://github.com/varun1505/awesome-software-factories

**Memory tooling**
- mem0 OpenMemory MCP: https://mem0.ai/blog/introducing-openmemory-mcp · Basic Memory (Markdown-native alternative): https://docs.basicmemory.com/start-here/why-basic-memory

Note: several process/review sources are practitioner or vendor write-ups; treat their numbers as indicative.
