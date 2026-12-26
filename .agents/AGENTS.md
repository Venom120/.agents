# AGENTS.md - editing the `~/.agents` repository

Rules for changing THIS repo (skills, commands, scripts, mcp, hooks). The rules that apply
to every project are in the root `AGENTS.md`. This layer holds what only this repo needs:
`.agents/commands/` (`/setup`, `/cp`) and `.agents/skills/` (`rebuild-combos`).

## Git, releases and dangerous operations

**CP flow:** when explicitly asked for `cp`, begin on private `local`, commit
there, copy the approved commit to `main` with cherry-pick, push only `main`,
then switch back to `local`. Never publish `local` or leave the checkout on
`main` after pushing.
- **Never** `commit`, `push`, `tag`, publish a release or bump a version unless explicitly asked in the current conversation; approval does not carry over. When asked to commit, stage everything that belongs to the change (including the user's own edits and deletions) and use a message that explains why.
- **No scratch files in commits** (run logs, `*.out`, `*.tmp`, `*.bak`, test/validate logs, caches); check the staged diff before committing.
- **Confirmation-gated:** deploys, restores, schema/data migrations, any delete, `drop_all`/`TRUNCATE`/`DROP`, force-push, volume wipes, secret/env edits, production or server access. Recommended hooks: (a) a shell hook that asks before destructive commands (`git reset --hard`, `git clean`, force-push, `docker … prune`, `down -v`, `TRUNCATE`, `DROP TABLE`, `DELETE FROM`, restore commands); (b) a hook that blocks `git commit`/`push` while temp files are present.
- If the container daemon is down, stop and ask. Use `127.0.0.1` rather than `localhost` on Windows. Never mutate a production stack from a dev session.

## The agent environment (`~/.agents`)
`~/.agents` is the **single source of truth** for reusable skills; harnesses see it through links or native discovery. Global skills live in `skills/`; skills that are off globally live in `library/<group>/<name>`. A project that needs one links to it (`scripts/link-skill.sh <name> <project>/.claude/skills`) and never keeps its own copy.

| Path | Purpose |
|---|---|
| `skills/<name>/SKILL.md` | reusable skills (third-party ones installed with `npx skills add <owner/repo> -g -s <name>`; lock file `.skill-lock.json`) |
| `scripts/setup.py [--harness a,b] [--apply]` | the `/setup` command: link `~/.agents`, hooks and branches, harness links, global instructions, this repo's `.agents/` layer (dry run by default) |
| `scripts/inventory.py` | read-only audit → `manifests/*.json`, `reports/changes-*.md` (added/removed/changed/broken); `--target`, `--project`, `--out` |
| `scripts/mcp-link.py --global \| --project <repo> [--apply]` | MCP servers from `mcp/servers.json` (machine-local, template `servers.example.json`): only `global` ones (headroom) are on everywhere; a project turns others on via `<repo>/.agents/mcp/settings.local.json` `enable`, and the script writes each harness's own file (Claude `.mcp.json`, OpenCode `opencode.json`, Codex `.codex/config.toml`) and links it. Dry run unless `--apply` |
| `scripts/link-skill.sh <name> [dir] [source]` | idempotent link of a skill into a harness or project (optional `source` = link from that folder, e.g. a project's `.agents/skills/<name>`) (junction on Windows, symlink elsewhere) |
| `manifests/decisions.json` | every keep/remove/restore decision + policy (so repeat audits do not re-ask) |
| `reports/`, `backups/`, `agents/`, `rules/`, `commands/` | reports with rollback lines; backups; harness adapters |

**Harness discovery (verify when versions change):** Claude Code `~/.claude/skills` (needs one link per skill) · OpenCode `~/.config/opencode/skills`, `~/.claude/skills`, `~/.agents/skills` · Codex `~/.agents/skills` (disable per skill in `~/.codex/config.toml`) · Antigravity `~/.gemini/config/skills` (link the whole folder) and per-project `.agents/skills`. Commands live in `~/.agents/commands` and each harness commands folder is linked to it (`scripts/link-commands.sh`); agents have different native formats per harness: keep each harness's adapter, never symlink across formats. MCP configs differ per harness (JSON/TOML/JSONC) — track names only, never print env/args/headers.

**Desktop-agent installation distinction:** skills live as real canonical
directories under `~/.agents/skills` and are linked only into Claude's
`~/.claude/skills`; Claude hook mods are separate
plugin directories under `~/.agents/mods/<name>` linked into
`~/.claude/mods/<name>`. A skill symlink does not activate a mod. A mod link
must preserve `.claude-plugin/plugin.json` and its hook registration files,
then Claude must be restarted. The current local mod inventory includes
`cache-keeper`; apply the same source-and-link procedure to future mods. Never
put a symlink or junction inside the canonical `.agents/skills` or `.agents/mods`
directories; import external sources as real directories first.

For a laptop installation or post-pull synchronization, the agent must read
`SETUP.md`. A fresh clone runs `python scripts/postpull.py --install` once; the
tracked hooks (`post-merge`, `post-rewrite`, `pre-commit`, `pre-push`) keep
`local` untracked, block direct commits on `main`, prevent publishing `local`,
and, after a `git pull` on `main`, copy what is new into `local` and run the sync
pipeline. From `local`, `python scripts/postpull.py` does the same. When there is
something new to copy, uncommitted changes to tracked files are **discarded**.
When the output contains
`CHOICE_REQUIRED: harnesses`, the user has not chosen harnesses yet: ask once
(multi-select over the detected list, flag `"verified": false` ones), then run
`scripts/sync.py --harness <answers> --apply`. The script saves the answer in
`.git/agents-sync.json`, refreshes `INDEX.md` and the inventory, and never asks
again; do not silently choose a harness, and re-ask only after
`--reset-choices`.

**Two slash skills:**
- `/skill-cleanup [harness|category|project <dir>]` — audit (usage, redundancy, token overhead, health), review items in batches with pros/cons and a KEEP/MERGE/CENTRALIZE/MOVE/DISABLE/REMOVE/INVESTIGATE recommendation, execute only approved decisions, verify, write a report with rollback lines. Idempotent.
- `/init-playbook [repo]` — analyse the repo, read the inventory, recommend only tools with a clear use here, ask, then keep `CLAUDE.md`/`AGENTS.md` within a startup budget: update in place, move read-on-demand text to `.claude/reference/`, refresh the marked tooling block and report context before/after.

**Policy:** never remove a *global* skill only because the current project does not use it. Valid reasons: the user asks, an older/duplicate copy, broken (e.g. depends on agents that do not exist), or heavy overhead that clearly overlaps another skill. Plugins stay where their harness installs them (moving breaks updates); centralise by reference. Never touch credentials, `auth.json`, `.env*`, OAuth files.
