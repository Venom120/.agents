---
description: Set up this clone of ~/.agents - link it to ~/.agents, choose harnesses, link skills, commands and global instructions, create the main/local branches. Safe to run again (it only asks about harnesses not linked yet).
---

Set up this repository on this machine. Run it inside the clone (normally `~/.agents`). Never print or edit credentials, OAuth files, `.env` files or MCP secrets.

1. **Look first.** Run `python scripts/setup.py` (a dry run: it changes nothing).
   - If it prints `CHOICE_REQUIRED: harnesses`, show the list of harnesses that are not linked yet (flag the unverified ones). Ask once which to add (multi-select, plus `none`). Then run `python scripts/setup.py --harness <answers>` again for the plan.
   - **Skills already on this machine are kept, not replaced.** If `~/.agents` is a different folder than this clone (the script says `STOP`; a Plannotator or `npx skills` install creates one), ask, then rename it to `~/.agents.bak`, clone into `~/.agents` and run setup from there. Also ask before moving any real (not linked) skill folder in a harness, such as `~/.claude/skills/<name>`, into `~/.agents.bak/skills/`. Never delete either.
   - Setup lists the backup's skills as `PLAN import` and on `--apply` copies them into `library/imported`, committed on the private `local` branch. They stay off until linked (`scripts/link-skill.sh <name>`); say so, and offer to link the ones the user still uses.
2. **Show the plan** (links to create, files written, branches) and wait for approval.
3. **Apply.** Run `python scripts/setup.py --harness <answers> --apply` (omit `--harness` when nothing new was chosen). It then:
   - makes `~/.agents` point at this clone (junction on Windows, symlink on macOS/Linux);
   - enables the tracked git hooks, creates the private `local` branch from `main` (never pushed) and switches to it;
   - links every global skill, the shared commands and the Claude mods into each chosen harness;
   - gives each harness the global instructions, `~/.agents/AGENTS.md` (Claude imports it from `~/.claude/CLAUDE.md`; a harness whose own file already has text is left alone and you get the line to add);
   - links this repo's own layer, `.agents/commands` and `.agents/skills`, into its harness folders.
4. **Tools the skills call.** Only after step 3, because these installers write into `~/.agents`. Check each with `--version`; for a missing one, ask, then install:
   - **plannotator** (plan and code review): follow https://github.com/backnotprop/plannotator.
     Its installer can change or remove skills in this clone. Run `git status` afterwards; if tracked files under `skills` or `commands` changed or were deleted, show them and ask before `git restore skills commands`. Leave new files where they are.
   - **graphify** (the `/graphify` skill; package `graphifyy`, double y): `uv tool install graphifyy`, then `graphify install --platform agents` to put the skill in `~/.agents/skills/graphify`, then `python scripts/sync.py --apply` to link it into the chosen harnesses. Needs `uv` (https://docs.astral.sh/uv).
5. **Report** each line the script printed: what was linked, and every `MANUAL` or `SKIP` with what the user must do by hand. MCP servers are not part of setup; they stay manual (`scripts/mcp-link.py`).
6. **Verify**: `git branch --show-current` prints `local`, and tell the user to restart the harnesses they linked.

Updates: `git pull` on `main` (or `python scripts/postpull.py`) keeps uncommitted edits by stashing and restoring them. If they clash with the update they stay in `git stash`; tell the user.

Rules: ask before applying; link only the harnesses the user chose; never overwrite an existing real file; do not commit or push.
