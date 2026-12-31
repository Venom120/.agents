# Desktop-agent setup and sync

This file is the entry point for a user's laptop AI agent. Attach it to the
agent after cloning or pulling this repository and say:

> Read `SETUP.md`, discover the AI harnesses installed on this laptop, ask me
> which detected harnesses to configure, then run the sync pipeline.

The agent must ask before installing or changing anything. It must not print,
copy, or modify credentials, OAuth files, `.env` files, or MCP secrets.

## One-time setup after cloning

Open the clone in a harness and run `/setup` (`.agents/commands/setup.md`, backed by
`scripts/setup.py`: dry run by default, `--apply` to change). It links `~/.agents` to
the clone, runs the steps below, asks which detected harnesses to link (asked once;
a later run asks only about harnesses not linked or declined before), links skills,
commands and `~/.agents/AGENTS.md` into them, and links this repo's `.agents/`
layer. A harness whose own global instruction file already has text is never
overwritten; the script prints the line to add. MCP servers stay manual.

Without an agent, or in a harness without `/setup`, run this once:

```powershell
python scripts/postpull.py --install
```

It enables the tracked hooks in `.githooks`, creates the private `local` branch
from `main` without an upstream, initializes submodules, and runs
`scripts/sync.py --apply`. The private branch intentionally does not track
`origin/main`, so it has no default pull target or ahead/behind counts. VS Code
may still show a Publish action; the pre-push hook rejects any attempt to push
the private branch.

On `main`, `git pull` runs the post-pull sync hooks. While on `local`, run
`python scripts/postpull.py`; it fetches the latest public `main` first. Either
way the flow is:

1. fast-forwards local `main` from `origin/main` when needed;
2. when `main` has something new, **discards uncommitted changes to tracked
   files** (commit first if you want them; untracked files are kept) and copies it
   into `local`: a merge when the two share history, otherwise a cherry-pick of
   the new commits. A conflict is aborted and reported, never left half done;
3. runs `scripts/sync.py --apply` with the harness choices saved for this clone;
4. leaves the checkout on `local`.

The pre-commit hook blocks direct commits on public `main` but allows CP
cherry-picks. The pre-push hook refuses pushes from `local` or pushes targeting
the remote `local` branch. On an existing clone, rerun
`python scripts/postpull.py --install` to enable the hooks and remove any
existing upstream from `local`. To skip the submodule download:
`git config agents.submodules false`.

## Pipeline

```text
discover harnesses
        |
ask which supported harnesses to configure
        |
sync source skills, commands, and Claude mods
        |
refresh inventory and INDEX.md
        |
check broken links and duplicates
        |
restart selected desktop agents
```

## 1. Clone or update the complete checkout

After cloning, initialize and pull every Git submodule before discovering or
syncing harnesses:

```powershell
git submodule sync --recursive
git submodule update --init --recursive
```

The sync pipeline then detects nested `SKILL.md` files inside submodule
repositories, copies them into real canonical `skills/<name>` directories,
and links those canonical skills to the selected harnesses.

For an existing checkout, update the parent repository and its submodules
together:

```powershell
git pull --recurse-submodules
git submodule sync --recursive
git submodule update --init --recursive
```

Run these commands on `local`. The agent must not switch to `main` for normal
work; use the documented `cp` flow only when the user explicitly asks to
commit and push.

## 2. Discover and ask

Run this read-only discovery from the repository root:

```powershell
python scripts/sync.py
```

The supported harness targets are:

| Harness | Detection path | Installation behavior |
|---|---|---|
| Claude Code | `~/.claude` | Per-skill links, shared commands, Claude mods |
| OpenCode | `~/.config/opencode` | Per-skill links and shared commands |
| Codex | `~/.codex` | Reads `~/.agents/skills` directly |
| Antigravity | `~/.gemini` | Whole-folder link at `~/.gemini/config/skills` |

Discovery also lists harnesses whose folder layout is not verified here: Hermes,
Copilot, Cursor and Kiro at their standard `~/.<name>/skills` path, plus any
`~/.<name>/skills` or `~/.config/<name>/skills` folder it finds. They get one
link per skill and are marked `"verified": false`; mention that when asking.

Ask the user which detected harnesses to configure. Do not infer consent from
detection alone. Example answer: `claude,codex,antigravity`; `all` and `none`
also work.

When no choice is saved, `scripts/sync.py --apply` (by hand, by the post-pull
hook, or by an agent) links nothing, prints `CHOICE_REQUIRED: harnesses` with the
detected list, and exits with code 3. The agent asks the user once, then runs the
command below. The answer is saved in `.git/agents-sync.json` (never committed)
and every later `--apply` and `git pull` reuses it without asking. To change it,
run `python scripts/sync.py --reset-choices` and ask again; to keep chosen skills
out of every harness on this machine add `--exclude name1,name2`.

## 3. Sync after confirmation

Run the approved selection:

```powershell
python scripts/sync.py --harness claude,codex,antigravity --apply
```

Replace the harness list with the user's answer. The sync is idempotent:

- source skills are real directories at `skills/<name>/SKILL.md`;
- canonical skills and mods under `.agents` are never symlinks or junctions;
- Claude, OpenCode and every other per-skill harness receive one link per skill;
- Codex reads the shared source directly;
- Antigravity receives a whole-folder link;
- shared commands are linked for Claude and OpenCode; Antigravity has no
  commands folder, so each command becomes a pointer skill under
  `~/.gemini/antigravity-cli/skills/<name>/SKILL.md`;
- every tracked mod under `mods/<name>` is linked to Claude's
  `~/.claude/mods/<name>` as a complete directory;
- existing real directories are never overwritten.

A Claude mod is not a skill. Its `.claude-plugin/plugin.json` and any
`hooks/hooks.json` must remain in the linked directory. Linking a skill alone
does not activate Claude hooks. Restart the affected desktop agents after a
successful sync.

## 4. Verify and keep the index current

The apply pipeline runs the read-only inventory and regenerates [INDEX.md](INDEX.md).
The index is the checklist of every source skill and tracked mod. After adding
or removing a skill, command, or mod:

```powershell
python scripts/sync.py --harness <confirmed-harnesses> --apply
```

To refresh only the tracked checklist without changing local harness links:

```powershell
python scripts/sync.py --refresh-index
```

Then inspect the generated inventory for broken links or duplicates:

```powershell
python scripts/inventory.py --dry-run
```

If the repository was updated with Git, pull first, then repeat this sync. The
laptop agent can be asked either to read this file from the checkout or to
receive the file as an attachment.

## 5. Source and branch safety

Keep the checkout at `~/.agents`. The `local` branch is private and is never
pushed; `main` is the sanitized public branch. A laptop sync may read and link
files, but it must not commit or push unless the user separately asks.

When the user asks for `cp`, follow this exact flow: start on `local`, commit
there, switch to `main`, cherry-pick the approved local commit, push only
`main`, then switch back to `local`. Never leave the checkout on `main` after
the push. Users should use only these two branches for this repository: do all
work on `local`; use `main` only as the sanitized branch that is published to
the remote. In this setup, `cp` means “commit and push” using that exact flow.

Never put secrets in this repository. External plugin checkouts should remain
ignored unless their distributable source is intentionally added under the
documented source directories. Copy imported skill directories into
`.agents/skills`; do not link them there.

See [README.md](README.md) for the skill/mod distinction and
[AGENTS.md](AGENTS.md) for the full operating rules.
