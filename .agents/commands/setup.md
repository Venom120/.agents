---
description: Set up this clone of ~/.agents - link it to ~/.agents, choose harnesses, link skills, commands and global instructions, create the main/local branches. Safe to run again (it only asks about harnesses not linked yet).
---

Set up this repository on this machine. Run it inside the clone (normally `~/.agents`). Never print or edit credentials, OAuth files, `.env` files or MCP secrets.

1. **Look first.** Run `python scripts/setup.py` (a dry run: it changes nothing).
   - If it prints `CHOICE_REQUIRED: harnesses`, show the list of harnesses that are not linked yet (flag the unverified ones). Ask once which to add (multi-select, plus `none`). Then run `python scripts/setup.py --harness <answers>` again for the plan.
   - If `~/.agents` is a different folder than this clone, the script says `SIDE`: that folder is left alone and this clone is used from where it is (for example `~/ai-orchestration`). On `--apply` it rewrites `~/.agents` paths in skills and instructions and commits that on `local` only. Point out every `retarget` line: those links currently lead somewhere else.
   - If it says `STOP`, stop and tell the user; do not move or delete anything.
2. **Show the plan** (links to create, files written, branches) and wait for approval.
3. **Apply.** Run `python scripts/setup.py --harness <answers> --apply` (omit `--harness` when nothing new was chosen). It then:
   - makes `~/.agents` point at this clone (junction on Windows, symlink on macOS/Linux);
   - enables the tracked git hooks, creates the private `local` branch from `main` (never pushed) and switches to it;
   - links every global skill, the shared commands and the Claude mods into each chosen harness;
   - gives each harness the global instructions, `~/.agents/AGENTS.md` (Claude imports it from `~/.claude/CLAUDE.md`; a harness whose own file already has text is left alone and you get the line to add);
   - links this repo's own layer, `.agents/commands` and `.agents/skills`, into its harness folders.
4. **Report** each line the script printed: what was linked, and every `MANUAL` or `SKIP` with what the user must do by hand. MCP servers are not part of setup; they stay manual (`scripts/mcp-link.py`).
5. **Verify**: `git branch --show-current` prints `local`, and tell the user to restart the harnesses they linked.

Rules: ask before applying; link only the harnesses the user chose; never overwrite an existing real file; do not commit or push.
