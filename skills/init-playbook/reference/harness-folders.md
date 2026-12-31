# Harness folders: plan first, link last

`/init-playbook <repo> <harness...>`: every harness name typed after the repo path gets a planned project folder (`<repo>/.<name>`). Nothing is created during research; the plan goes into the Step 3 message. Names: claude, opencode, codex, cursor, antigravity (or gemini), or any other. No name typed: plan only the active harness (if it requires a project folder; `antigravity` / `agy` and `codex` read `<repo>/.agents` and `AGENTS.md` natively, so do not create `.claude/` or `.gemini/` unasked) and any harness folders that already exist.

## What each harness reads (confirm "verify" rows in its current docs before linking; show the result in the plan)

| Harness | Folder | skills | commands | agents | reference | Never link (harness-specific) |
|---|---|---|---|---|---|---|
| claude | `.claude` | same | same (md) | same (md) | same (md) | `settings*.json`, `rules/`, `hooks/` |
| opencode | `.opencode` | same | same (md) | same (md) | no | `opencode.json`, `plugins/` |
| codex | `.codex` | reads `.agents/skills` itself: no link | no | no | no | `config.toml` |
| cursor | `.cursor` | verify | same (md) | no | no | `rules/` (`.mdc`), `mcp.json` |
| antigravity | `.gemini` | reads `.agents/skills` natively (verify `.gemini`) | no (TOML) | no | no | `settings.json` |
| other | `.<name>` | research | research | research | research | research |

"same" = same file format as `<repo>/.agents/<sub>`. `AGENTS.md`: antigravity (`agy`), opencode, codex and cursor read it natively; Claude reads `CLAUDE.md`.

## Linking (end of Step 4, only after `.agents/` holds the approved skills, commands, agents, `reference/`, and `AGENTS.md`)
Per harness (only when that harness is active, explicitly passed, or its folder already exists), in this order, using `bash ~/.agents/scripts/link-skill.sh <name> <target-dir> <source>` (it creates `<target-dir>/<name>` -> `<source>`; junction on Windows, symlink elsewhere; idempotent):
1. **Whole folder** when every folder the harness reads from is "same" and `<repo>/<harness folder>` does not exist: `link-skill.sh <folder-name> <repo> <repo>/.agents`. Ask first; skip when the harness folder also holds anything in its "Never link" column (e.g., `.claude` if `settings.local.json` or `rules/` is needed).
2. **Matching subfolders** otherwise: for each "same" sub (`skills`, `commands`, `agents`, `reference`) that exists in `<repo>/.agents`: if `<repo>/<harness folder>/<sub>` is absent or empty, `link-skill.sh <sub> <repo>/<harness folder> <repo>/.agents/<sub>`.
3. **A real, non-empty subfolder** (project-owned files): never replace it. Link each shared skill into it one by one (`link-skill.sh <skill> <repo>/<harness folder>/skills <repo>/.agents/skills/<skill>`).
4. Rows marked verify or research that are still unconfirmed: link nothing, list what is missing.

Keep every link out of Git (`.git/info/exclude`). Report one line per link: made, already linked, or skipped and why.

## MCP is manual
Never link MCP files here. The user enables servers in `<repo>/.agents/mcp/settings.local.json`, then `python ~/.agents/scripts/mcp-link.py --project <repo> --apply` writes each harness's own file.
