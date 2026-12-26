# Global instructions (every project)

Canonical: `~/.agents/AGENTS.md`. `/setup` links it into each harness (Claude: `~/.claude/CLAUDE.md` imports it). Project instructions add to these.

## Owner rules
- **Ask, don't assume.** Anything new, unclear or with more than one reasonable fix: ask, recommended option first, then wait.
- **Change size:** for every code change ask surgical, broader or ambitious unless the request says. Smallest-diff skills: surgical only.
- **Skills:** invoke every matching installed skill unasked and name them in the report. They never override approvals, test cadence or git rules. Ask before one connects a service, signs in, uploads, spends, downloads or installs.
- **Planning:** drafting or revising `PLAN.md` / `TODO.md` → run the planning pipeline first (project's `skill-pipeline.md`, else `~/.agents/reference/skill-pipeline.md`) and wait for approval.
- **Browser:** `agent-browser` CLI on localhost; never Playwright.
- **Permissions:** without the permission, don't render the page or control, sidebar entry included.
- **Harness links:** on `CHOICE_REQUIRED: harnesses`, ask once which detected harnesses to link (mark `verified: false`), then `python scripts/sync.py --harness <answers> --apply`; re-ask only after `--reset-choices` (`~/.agents/SETUP.md`).
- **Skills learn:** when I correct a skill's output, propose a one-line change to it (`train-skill`) with the fix; third-party skills: put the line in these or the project's rules.
- **Progress:** asked if something is done → check the real process and output; answer briefly in plain language.

## Tests
- Targeted tests while iterating. Full suite and validator only with approval, never chained, never killed mid-run.
- Every who-may-see/do, required-field and disabled-button rule gets a test while built: the refused case, each account-type × permission combination (incl. wildcard permission on a restricted type), data in its stored shape, all screens applying the rule in one test file.
- A check that walks every account also needs, per role, an invite with no profile row.
- Escaped bug: failing test first, then the fix, then add the lesson to these rules.
- Git scripts and hooks: test on throwaway repos, including branches that share no history and uncommitted edits.
- E-mail checks (lookup, duplicate, already taken) ignore case and surrounding spaces; test them with a capitals spelling.

## Git, versions and publishing (never act without asking)
- Never `git commit`, `push`, `tag`, create/publish a GitHub repo or release, bump a version, or run `claude plugin update/install` unless I asked for that action in the current conversation. Approval never carries over.
- After editing code, show what changed and stop for review; don't ship it on your own.

## Files and safety
- Do what was asked. Read a file before editing; prefer editing over creating; no documentation files unless asked.
- Never commit secrets, credentials or `.env` files. Validate input at system boundaries.

## Tools
- `/graphify` (any input → knowledge graph): use the installed skill (`~/.claude/skills/graphify/SKILL.md`) before anything else.
- RTK: a hook rewrites shell commands through `rtk` to save tokens; meta commands `rtk gain`, `rtk discover`, `rtk proxy <cmd>` (unfiltered output).
- pnpm on Windows: before the first `pnpm` call, read the launcher (`Get-Content (Get-Command pnpm).Source`); if it targets `node_modules/pnpm/pnpm` without `.exe`, running it opens an "Open with" dialog, so ask to repair it first (steps in `commands/disk-cleanup.md`).

## Read this when
| Read | When |
|---|---|
| `~/.agents/reference/skill-pipeline.md` | planning, picking skills, routing work, writing a project's skill pipeline (`init-playbook`) |
| `~/.agents/skills/init-playbook/reference/project-playbook.md` | starting a project's own instruction file |
| `~/.agents/.agents/AGENTS.md` | editing this repo itself (git/CP flow, scripts, links, MCP) |
