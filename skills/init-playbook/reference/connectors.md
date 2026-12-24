# Connectors and startup cost (Claude Code only)

Goal: tool definitions of servers a project does not use never reach the model.

## claude.ai connectors (account-level: Docs, tldraw, Fonts, Figma ...)
- Setting: `"disableClaudeAiConnectors": true` in `<repo>/.claude/settings.local.json` (documented, code.claude.com mcp.md). Merge, keep existing keys.
- It is all-or-nothing. There is no per-connector allow-list for connectors; individual ones are toggled in `/mcp` (per user, not per project).
- A `true` is honored from any scope and cannot be lifted by a project. So never set it globally. Leave it unset globally and set `true` in each project that does not need connectors. A project that does need them leaves the key out; tell the user which ones to keep on in `/mcp`.
- Do not use `set_session_connector_enabled`: it changes the whole account, not the project.

## Plugin-provided servers (`plugin:<plugin>:<server>`)
- Turn the plugin off for the project: `"enabledPlugins": {"<plugin>@<marketplace>": false}` in the same file. Key format is inferred; confirm with `/plugin` and `/mcp`, and say so if it does not take.
- Plugins whose servers show `needs_auth` or `failed` and that the project does not use are always candidates to turn off.

## Local servers
- Only `headroom`-style global servers from `~/.agents/mcp/servers.json` (see `scripts/mcp-link.py`). Others via `enable`.

## Deferral
- `ENABLE_TOOL_SEARCH` (default on for current models) defers MCP tools until needed. It does not remove them. Use the settings above to remove.

## Ask first
List what was found (connectors, plugin servers) and what will be turned off, then write only on approval.
