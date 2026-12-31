---
name: project-blueprint
description: Audit any codebase against the reusable "blueprint" folder structure (DTO-first layering, mock/real API switch, RBAC shared folders, themed UI, docker dev/server, validator order, module READMEs), draw the current vs target data flow as diagrams reviewed in Plannotator, then turn the approved blueprint into a Spec-Kit conversion plan. Also scaffolds a new project from bundled templates. Use when the user says "blueprint", "convert this project to our structure", "sync folder structure", "start a new project with our rules", "draw the data flow", or asks to fix how a project handles database access, models, schema changes or migrations.
---

# project-blueprint

## Capability-first rule (never force a stack or unused layers)
This skill works for any project. **Always detect the project's real stack and capabilities first**—its languages, frameworks, package manager, folder names, naming style, test runner, ORM, and deployment model. Never introduce a framework, library, database, API layer, RBAC folder, or container setup the project does not actually use.
- **Capability gate first:** `audit.py` detects `has_backend`, `has_frontend`, `has_api_calls`, `has_rbac`, `has_docker`, and `has_paas_deploy` from manifests, folders, and source code before evaluating rules.
- **Prune inapplicable rules immediately:**
  - No backend & no API calls (`fetch`, `axios`, `api/`): `routes/`, `services/`, `repositories/`, `models/`, `dto/`, `api/`, `mock/`, and `fixtures/` are `N/A`—never suggest or diagram them.
  - No RBAC / roles (`roles/`, `require_roles`, `permissions`): `shared/` cross-role folders and `<role>/` subdirectories are `N/A`—keep `pages/` and components flat by feature/area.
  - No Docker / self-hosted gateway (e.g. static or PaaS deploy via Netlify, Vercel, Cloudflare): `Dockerfile`, `server.Dockerfile`, `docker-compose*.yml`, `nginx`, and `post-receive` are `N/A`—do not invent them; ask the user whether they want to set up Docker or skip it.
  - No environment variables (`.env*`, `import.meta.env`, `process.env`, `os.environ`): mark `.env.example` / `.env.server.example` as `N/A` and ask the user whether to skip env scaffolding or add it.
- **Project-specific & user-approved:** Never apply generic blueprint items without confirming with the user first. Present what was detected, propose only the items that fit the project, and wait for explicit approval before editing `blueprint.md` or generating a conversion plan.
- **Respect real folder names:** Use the project's real folder names (for example `handlers/` instead of `routes/`).
- The files in `templates/` only illustrate a rule (shown in TypeScript, Python and Docker). Translate the idea into the project's own language and conventions; copy a template literally only when the project already uses that stack.
- For a new project, ask the user for the stack and capabilities of each module before writing any file.
- Rules live in `reference/rules.md`; read it first.

The project's own instructions (CLAUDE.md etc.) still apply. Defaults if it has none: ask instead of assuming; ask the change size; never commit or push unasked; no code before an approved spec (Spec-Kit if installed, otherwise a written plan the user approves).

## Modes

| User says | Do |
|---|---|
| "new project" / "scaffold" | Mode A |
| "audit" / "is it synced" | Mode B steps 1-2 only |
| "convert" / "blueprint this" | Mode B all steps |

### Step 0 (both modes): instructions preflight
Check the target repo root for `CLAUDE.md` (or `AGENTS.md`).
- **Found:** continue.
- **Missing:** ask the user to run the `init-playbook` skill on the repo first (it generates the project's instructions and tooling playbook; it is read-only until the user approves). Wait; do not continue until it is done or the user says to skip.
- **`init-playbook` itself not installed** (no `~/.agents/skills/init-playbook` or `~/.claude/skills/init-playbook`): ask the user whether to install it automatically. On yes, find and install it with the `find-skills` skill (it asks before installing), then ask the user to run it. On no, continue without it.
For a new project (Mode A) the repo may not exist yet: do this check after the target dir is created in step 3.

### Mode A: scaffold a new project
1. Ask: project name, target dir, stack per module (backend / frontend / docker / nginx), roles (RBAC yes/no).
2. Use `templates/` as illustrations only: write each file in the stack the user named (language, framework, tooling), skip what does not apply, and skip what the user declines.
3. Create the module READMEs from `templates/MODULE_README.md` and `docs/guides/` (one guide per flow).
4. Report what was copied and what was left out. No commit.

### Mode B: audit and convert an existing project
1. **Audit.** Run `python <skill>/scripts/audit.py <repo>`. It detects the project's real capabilities (`has_backend`, `has_frontend`, `has_api_calls`, `has_rbac`, `has_docker`, `has_env`, `has_paas_deploy`) and writes `<repo>/.blueprint/audit.json` and `<repo>/.blueprint/blueprint.md`. Show the detected capabilities and checklist (`OK` / `MISSING` / `DIFFERENT` / `N/A`).
2. **Confirm scope & optional infra with the user (before Research/Plannotator).** Ask the user explicitly (with recommended options first) which modules are in scope and whether to skip or add unconfigured items:
   - If `has_docker` is false: ask whether to skip Docker/Compose/nginx or set them up (recommend skipping when `has_paas_deploy` is true).
   - If `has_env` is false: ask whether to skip `.env.example` / `.server.env.example` or add them (recommend skipping when no env vars are used).
   - Confirm which project-specific improvements (e.g. `README.md`, `ThemeProvider`/`ThemeToggle`, `docs/`, tests) the user actually wants. Wait for user approval.
3. **Research.** Read the code the audit points to (use `graphify` if installed). Trace the real data/component flow for the approved scope only. If the project has a database, also check it against `reference/rules.md` section 11 and report each violation and schema defect with `file:line`, what breaks, and the suggested fix, most severe first. The `db.*` rows of the audit only say where to look: also read what runs at startup (deletes, backfills, concurrent workers), build the database from nothing on paper (does `migrate` alone create every table?), and follow each delete and status change to its dependent rows. While reading, report missing authentication or permission checks on the routes too, even though they are not a database rule.
   - **Asked only to find bugs** (or nobody can answer): skip the step 2 questions, take the whole area asked about as scope, write under the folder given (`audit.py --out`), report, and stop before Plannotator. Write findings to `<repo>/.blueprint/research.md` (short: flow, gaps, risks).
4. **Review in Plannotator.** First edit `blueprint.md` with what research and user confirmation established (real folders, only approved components/arrows). Then open it with the `plannotator` tool (`action: annotate`, `target: <repo>/.blueprint/blueprint.md`, `gate: true`), or without that tool `plannotator annotate <repo>/.blueprint/blueprint.md --gate --json` in the background. Never build a custom canvas or HTML page. If `plannotator` is not installed, ask before installing it; meanwhile show the file and take comments in chat. Wait.
5. **Apply the comments.** Edit `blueprint.md` and reopen until approved. In the target diagram each group is a module, each box a folder or file group, each arrow an allowed dependency or data flow (`<-->` two-way). Only include Dockerfile/env examples inside a module's group if Docker/env was approved. Report anything unclear.
6. **Clarify.** Ask the user (AskUserQuestion, recommended option first) about every remaining decision: the change size (surgical / broader / ambitious), naming collisions, what to keep, what to delete, risky moves (schema, deploy, routes), test cadence. No open question may remain.
7. **Plan via Spec-Kit** (if the speckit skills are not installed, write the same spec, plan and task list as markdown under `specs/` and ask for approval). Run `speckit-specify` -> `speckit-clarify` -> `speckit-plan` -> `speckit-tasks`. The plan must contain: a move table (old path -> new path), import fixes, approved folder/theme/doc changes, and a verification step per slice (`incremental-implementation`). Stop and wait for approval. Never run `speckit-implement` or move files in this skill.
8. Report: skills used, files written in `.blueprint/`, open risks.

## Files
- `reference/rules.md`: the generic rules (layering, DTOs, RBAC, mock, tests, docker, docs, database models + migrate).
- `reference/flow.md`: data-flow diagrams (backend and frontend).
- `reference/validate-and-tests.md`: validator order, fixtures vs bulk mock, test cadence.
- `reference/adr-catalog.md`: reusable architectural decisions with one-line why.
- `templates/`: `api/`, `dto/`, `mock/`, `theme/` (palette + context + toggle); `modules/<backend|frontend|nginx>/` (Dockerfile, server.Dockerfile where needed, `.env.example`, `.server.env.example`, `.db.env.example`, `.db.server.env.example`); `root/` (docker-compose.yml, docker-compose-server.yml, post-receive); `MODULE_README.md`.
- `scripts/audit.py`: stdlib-only auditor and `blueprint.md` generator (`scripts/test_audit.py` checks it).

## Learn
When the user corrects what this skill produced, propose a one-line change here (`train-skill`).
