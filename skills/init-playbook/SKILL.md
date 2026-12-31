---
name: init-playbook
description: Analyze a repository and generate or update its CLAUDE.md / AGENTS.md as a skill-and-MCP-aware execution playbook, including a re-runnable "Available AI Tooling & Recommended Workflows" section that recommends only the installed skills, commands, MCP servers and plugins that fit the project. Use when starting or refreshing AI setup for a repo, or when project requirements change.
argument-hint: "[repo path] [harness names, e.g. cursor opencode]"
---

# TASK: lean, project-aware AI playbook

Arguments: `$ARGUMENTS`. A path is the repo (none = current directory; do not ask). Other words are harness names whose project folders to plan (`reference/harness-folders.md`).
**Read-only until the user approves.** Never print secrets (MCP env/args/headers, tokens).

## Budget and layout (everything auto-loaded costs tokens every session)
Any harness. `.claude/` paths, `CLAUDE.md`, `paths:` scoping and `settings.local.json` are **Claude only**; elsewhere use the active/requested harness's files (`AGENTS.md` for `agy`/Antigravity, `opencode`, `codex`, `cursor`), same split (short loaded file, reference on demand).
- Project instruction files loaded at start: about 3k tokens or less; `AGENTS.md` / `CLAUDE.md` about 80 lines; its tooling block 10 lines. Over budget: say so, propose moves.
- Root instruction file (`AGENTS.md`, or `CLAUDE.md` for Claude): only what every task needs (ask-first, approval gates, hard safety rules, short snapshot, auto-invoke line) plus a **Read-when table** (`Read this | When | Why`; docs go there, never `@`-imported) with observable triggers ("before editing under `Backend/`", "when drafting `PLAN.md`"), never "if relevant".
- `.agents/reference/` (root-level canonical location, read on demand): `skill-pipeline.md`, `ai-tooling.md`, long playbook or orchestration text.
- `.claude/rules/` (Claude only): only files with `paths:` frontmatter (others always load; keeping one needs a stated reason).
- Safety rules (destructive actions, production, secrets, git) stay in the root instruction file (`AGENTS.md` / `CLAUDE.md`), never only behind a reference.
- `AGENTS.md` uses the same plain table (no `paths:` scoping).

## Step 1 — Inventory (read-only)
1. **Baseline:** estimate startup size as bytes / 4 of the instruction files that load at start (an estimate). Never launch another harness's CLI or ask the user to run or paste anything.
2. **Project:** README, dependency manifests, folder tree, build/test/lint/run commands, tests, CI, Docker/deploy, DB/migrations, frontend, docs. Work out what it DOES and its main flows.
3. **Instruction files:** `CLAUDE.md`, `AGENTS.md`, `.claude/` (agents, commands, skills, rules, reference, hooks, settings), `.agents/`, `.mcp.json`, `.cursor/`, `.codex/`. Note hard rules, marked tooling blocks, over-budget files, `@` imports, unscoped rules, duplicated text.
4. **Installed tooling (real, not assumed):** run `python ~/.agents/scripts/inventory.py --project <repo> --out <scratch>/inv.json` and read skills (open a SKILL.md only if relevance is unclear), commands, agents, plugins, MCP servers (names/transport only), hooks, plus off-by-default items: `library` (`~/.agents/library/<group>/<name>`, not linked) and disabled plugins. Flag skills in harness folders that are not centralized (`/skill-cleanup`).
5. **Gaps:** invoke `find-skills` (not ad-hoc `npx skills find`) with stack/domain keywords; shortlist up to 5. **Install nothing** until approved; then never with `-g`: run from `<repo>`, check it landed in `<repo>/.agents/skills`, else move it there.

## Step 2 — Recommendations
Only items with a clear use in THIS repo.
- **Skills:** relevant (name, path, why), redundant, worth creating.
- **Session team** (`session-teams`): only with 2+ recurring roles with separate outputs; name each role's output file, who it reports to and what it may touch; else "single session".
- **Model routing** (`cost-routing`): task types → `haiku` / `sonnet` / `opus`, agent types worth a `model:` pin. The mod is opt-in: never enable it.
- **Commands, MCP servers** (installed vs. needs install/config; mark credentials), **plugins** (only if not already covered).
- **Skill pipeline:** draft prompt → skills map (Step 4), including skills new since it was last written; ones that open a waiting UI, cost money or send data out are "ask first".
- **On/off:** the global setup is a slim baseline. Library skills to link, plugins to enable, MCP servers on/off, one reason each. Flag plugins that duplicate global skills (e.g. `agent-protocols:*`) and their startup cost. Keep earlier answers on a re-run.
- **Missing tooling and conflicts:** options, your recommendation, what each changes.

## Step 3 — STOP and ask (one message)
On/off choices, the harness folders to create and link (typed plus existing, or active harness if it needs one; whole-folder vs subfolder plan), conflicts, which installs, unclear workflow or repo-specific "never do this" rules (not the default hard rules), and for existing files a table: section or rule → stays / moves (where) / merged / dropped as duplicate, with the expected size after. A pipeline already in `.claude/rules/` or `.claude/reference/` moves to `<repo>/.agents/reference/` only on approval. Wait. Don't guess.

## Step 4 — Write (after approval)
Apply only approved on/off choices:
- Skills (library or global): `bash ~/.agents/scripts/link-skill.sh <name> <repo>/.agents/skills` first. Never copy a shared skill into a repo; for an existing copy, compare, offer to move newer content to `~/.agents`, link.
- **Last:** link each chosen or existing harness folder to `.agents` per `reference/harness-folders.md` (whole folder if same format, else matching subfolders including `reference/` when applicable), links out of Git. Only create `.claude/` and junction/symlink it to `.agents` when the active harness is Claude, `claude` is in `$ARGUMENTS`, or `<repo>/.claude/` already exists. MCP stays manual.
- Plugins (Claude only, when `.claude/` is used): `enabledPlugins` in `<repo>/.claude/settings.local.json`, keeping existing keys. Claude connectors and unused plugin servers: off per project (`reference/connectors.md`). MCP: only global ones are on by default. Approved others go under `enable` in `<repo>/.agents/mcp/settings.local.json`, then `python ~/.agents/scripts/mcp-link.py --project <repo> --apply`.
- claude.ai connectors and app-managed plugins: print a checklist.

Template for a new instruction file: `reference/project-playbook.md`. Update existing files in place. When moving text, preserve rule wording and numbering, then grep and update every pointer to it. Write `CLAUDE.md` only if the active/chosen harness is Claude or `CLAUDE.md` already exists; otherwise write `AGENTS.md` (or the chosen harness's instruction file). Tooling text names only what is on here.
- **First run:** root instruction file (`AGENTS.md` or `CLAUDE.md`) = snapshot (stack, layout, run/test/lint commands), hard rules (`reference/default-hard-rules.md` as is, no question; plus approved repo-specific ones), learning rule, Read-when table. Capability map and execution playbook (Understand → Match → Plan → Approve → Implement → Verify → Review) go in `<repo>/.agents/reference/`.
- **Every run, tooling:** the full "Available AI Tooling & Recommended Workflows" section goes in `<repo>/.agents/reference/ai-tooling.md` (relevant skills with paths, commands, MCP, plugins, workflows, model per task type, session team if recommended, tools "not installed"). In the root instruction file (`AGENTS.md` / `CLAUDE.md`), replace only the block between `<!-- ai-tooling:begin -->` and `<!-- ai-tooling:end -->` (10 lines): matching skills are invoked without being asked, plus pointers to the two `.agents/reference/` files. Pointers, never copied skill text; no duplicate entries.
- **Every run, pipeline:** update `<repo>/.agents/reference/skill-pipeline.md` (never `.claude/reference/` as the source), under 60 lines, keeping the user's rows and choices:
  1. **Auto-invoke** every matching skill, listed or not, and name them in the report; skills never override approvals, test cadence or git rules.
  2. **Change size:** ask surgical / broader / ambitious for each code change unless stated; smallest-diff skills only for surgical.
  3. **Planning**, ALWAYS for `PLAN.md` / `TODO.md`: understand → size and questions → design (user-typed commands) → `be-ambitious` ideas as optional items → spec if unclear → domain skills → `Skills:` line and test plan per phase → offer `plannotator-annotate` (open only on a yes) → wait for approval.
  4. **Prompt → skills table:** only this repo's task types, skills in order, only inventory names (candidates: `reference/pipeline-rows.md`).
  5. **Limits:** ask first (external service, sign-in, upload, spend, download, install, waiting UI); banned tools; owner-typed skills (`disable-model-invocation` and any reserved); no agents, full test gates or commits because a skill says so.
- If a plugin is turned off, remove its names from the pipeline.

Ask about any choice the user has not made.

## Step 5 — Verify
Re-measure and report before/after against the budget. Check every referenced path exists and moved paths grep clean.

## Step 6 — Prompt audit (setup already there)
Only when Step 1 found an existing playbook (the `ai-tooling` block or `skill-pipeline.md`).
1. Check `claude-api` is in the orchestration, as it should be: the skill is installed and linked, and `skill-pipeline.md` and `ai-tooling.md` name it for prompt and agent-config work. Missing: propose adding it and wait for approval.
2. With it in place, ask the user to run `/doctor prompt-audit`. It is theirs to type.

## Constraints
No installs, no edits outside the instruction files (`.agents/reference/` and harness reference/rules included) and approved on/off changes, no destructive commands without approval. Reference only real names/paths. No commit or push.

## Final output (always)
1 Project analysis and stack. 2 Context before/after. 3 Relevant skills. 4 Commands. 5 MCP servers. 6 Plugins. 7 Missing tooling. 8 Files changed (and which decisions were the user's). 9 Recommendations needing approval.
