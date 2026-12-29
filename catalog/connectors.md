# Connector catalog

## Global (added once by hand, available in every repo)

| Connector | Used for | Setup needed |
|---|---|---|
| `bitbucket` MCP (`@aashari/mcp-server-atlassian-bitbucket`) | PRs, comments, diffs, pipelines | Credentials in `~/.mcp/configs.json`; copy `templates/mcp-configs.example.json` and fill it in yourself |
| Obsidian vault | Cross-project notes (`~/.claude/workflow/vault`) | none: read and written as plain Markdown files |
| `mcp-obsidian` | The same vault through Obsidian's Local REST API, while Obsidian runs | `bin/mcp-obsidian`; the key stays in `~/.mcp/configs.json` |
| `context7` plugin | Current library and framework docs | none |
| LSP plugins (TypeScript/JS, Python, Swift) | Definitions, references, diagnostics | Install the language servers yourself |
| Sentry | Errors and traces | Already connected as a claude.ai connector |

## Per project (added by `/bootstrap-project` when the stack matches)

MCP servers go in the repo's `.mcp.json`. Never put secret values in it: use `${VAR}` and set the variable in your shell profile. Plugins go in project scope: `claude plugin install <name>@claude-plugins-official --scope project`.

### Kubernetes (`detect-stack` reports `kubernetes_paths`)
Read-only, core and config tools only. Uses your current `kubectl` context, so switch context before asking.
```json
{
  "mcpServers": {
    "kubernetes": {
      "command": "npx",
      "args": ["-y", "kubernetes-mcp-server@0.1.3", "--config", "${HOME}/.claude/workflow/catalog/kubernetes-readonly.toml"]
    }
  }
}
```

### MongoDB (`services` includes `mongodb`)
Read-only. Set `MDB_MCP_CONNECTION_STRING` in your shell profile, pointing at a read-only user where possible.
```json
{
  "mcpServers": {
    "mongodb": {
      "command": "npx",
      "args": ["-y", "mongodb-mcp-server@3.4.0", "--readOnly"],
      "env": { "MDB_MCP_CONNECTION_STRING": "${MDB_MCP_CONNECTION_STRING}" }
    }
  }
}
```

### Qdrant (`services` includes `qdrant`)
Default: the `qdrant-skills` plugin (Qdrant know-how for search, indexing and scaling), in project scope.
Optional, only if Claude should search one collection directly: `mcp-server-qdrant` (`uvx mcp-server-qdrant`, env `QDRANT_URL`, `QDRANT_API_KEY`, `COLLECTION_NAME`). It brings its own embedding model, so results only make sense for collections embedded the same way.

### Web front-ends (`frameworks` includes react, next, vue or vite)
The `playwright` plugin, in project scope, for scripted end-to-end checks. For quick manual checks the desktop app's built-in browser is enough.

### Not connected by default
Postgres, Redis, Stripe and cloud consoles. Add one only for a specific need, read-only, and record it here.
