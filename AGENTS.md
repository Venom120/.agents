# AGENTS.md — plug-and-play agent playbook

The rules below were distilled from a large production codebase (layered
FastAPI + React app). Stack-specific names are examples: swap in your
equivalents, keep the discipline.

## P. Project profile (fill in)
- **Stack / layout:** `<languages, frameworks, folders, ports>`
- **Commands:** build `<…>` · run `<…>` · test `<…>` · lint/typecheck `<…>` · e2e/lifecycle check `<…>`
- **Deploy:** `<how code reaches production>` · **Environment:** secrets only in git-ignored env files, never in compose/CI files
- **Docs index:** `<README per folder, numbered flow guides, ER diagram, PLAN.md, TODO.md>` — read the folder README + matching guide before working in a folder.

## 1. Operating principles
> **TOP RULE — ASK, DON'T ASSUME.** Never act on your own for anything new, out of scope or not explicitly asked (extra tests, scripts,
> refactors, "smoke tests", tangents). Present the plan, get explicit approval, then act. If behaviour is not established by code,
> docs or this file: inspect, state the ambiguity, ask ONE focused question with minimal options, wait.
1. **Change size is chosen per task, never assumed.** For every task that changes code, ask **surgical** (smallest correct diff), **broader** (fix the surrounding area too) or **ambitious** (redesign toward the goal), unless the request already says; recommend one. Add nothing outside the chosen size. Smallest-diff skills (`ponytail`, surgical-edit guidance) apply only to surgical. Reading, approvals and verification are never skipped.
2. **Approval gates:** schema/model/architecture changes, new dependencies, app-shell/routing changes, large refactors, doc edits (one "update
   docs" approval covers every affected doc), installs of skills/plugins/MCP, anything destructive (§13).
3. **Never revert** the user's (or a prior session's) changes without asking; explain the impact of reverting versus keeping.
4. **Report honestly:** what changed, what was verified, what failed (with output), what was skipped, remaining risks. Do not claim "done" without a real check.
5. **Learn:** when corrected, or when you hit a major convention/gotcha, propose adding it here (edit in place; push detail into docs).
6. **Use skills without being asked.** At the start of every task, and when its phase changes, invoke every installed skill that matches (start from the project's `skill-pipeline.md`; if none fits, search and ask before installing). Name the skills used in the report. Skills never override approval gates, test cadence or git rules. Ask before a skill connects a service, signs in, uploads, spends, downloads or installs; run owner-typed skills only when the user types them.
7. **Progress questions:** when asked whether something is done, check the real process and its output (not memory), take repeated readings if asked, and answer briefly in plain language.

## 2. Workflow (every non-trivial task)
1. **Understand** — read this file, the folder README, the matching guide, then the code. Trace the whole flow before editing.
2. **Match** — invoke the matching skills from the project's skill pipeline, then pick agents/MCPs from §4. If none fits, search for a skill and **ask before installing**.
3. **Plan** — steps, files, risks, verification. Independent steps → parallel subagents, **one folder/area per subagent**; research before implement; never send an implementer in cold.
4. **Approve** — present the plan; wait for the go-ahead on anything major or ambiguous.
5. **Implement** — compile/typecheck each file after editing; follow the surrounding code's idiom, naming and comment density.
6. **Verify** — run the project's real checks (§7); fix root causes, not symptoms (grep every caller of what you change).
7. **Review & report** — review the diff; then summarise (what / verified / risks); ask about docs.

**Task routing — Spec Kit vs EGM:** before any implementation work, size the change. Small/medium tasks with limited blast radius → suggest Spec Kit: in the target project run `specify init <project> --integration opencode` once, then `/speckit-constitution`, `/speckit-specify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-implement`, `/speckit-converge` (one at a time, reviewing each). Complex work with a large blast radius → EGM only (`/egm-*` skills, §3); do not substitute Spec Kit for it. This does not replace §2 approval gates or §3 `PLAN.md`/`TODO.md`.

**Subagents:** may write tests but **never run suites** — only the parent runs them. Put `ONLY YOU (the parent) WILL RUN THE TESTS` in every subagent prompt that touches tests, and repeat the relevant rules in the prompt (they do not inherit this file).

## 3. Planning documents (`PLAN.md` + `TODO.md`)
- **PLAN.md** is phase-divided: Research · DTO/types · Repository · Service/Router · Frontend types/API · Frontend page · Tests · Docs. Each phase has Goal / Blast radius / DB / API / Optimization and a mermaid diagram where it helps. **TODO.md** mirrors it as checklists; keep both in sync at every phase gate.
- **A plan is not final until its questionnaire is.** Every question the agent has is asked (structured question tool) and settled BEFORE the plan is presented as final or any phase starts; record each answer in both files. Settled decisions are not relitigated.
- State the defaults you chose ("veto any"), the risks (each pauses its phase and returns to the user), and a verification matrix.
- Ambiguity or a caveat found mid-implementation pauses the phase and goes back to the questionnaire; log it in TODO.md.

### Planning pipeline — ALWAYS when `PLAN.md` / `TODO.md` is drafted or revised
Run in order; skip a step only when its condition is not met, and say so in the plan.
1. **Understand** the code and docs. 2. **Ask** the change size and every open question. 3. **Design** large or multi-phase work first (the user types the `/egm-*` commands). 4. **Ambition lens** for new features: `be-ambitious`; its ideas go into the questions as optional items, nothing enters the plan without a yes. 5. **Requirements:** `spec-driven-development` when the need is unclear. 6. **Domain skills:** invoke every one the work touches. 7. **Write** with `planning-and-task-breakdown`; each phase lists its `Skills:` and a test plan. 8. **Approve:** offer to open the plan in Plannotator (`plannotator-annotate`; open it only on a yes), then wait. Offer `plannotator-review` the same way before a commit.

## 4. Capability routing
The skills/commands/MCP servers you actually have live in `~/.agents` (see §14); `/init-playbook` writes this project's real map to
`.claude/reference/ai-tooling.md` and a short pointer block between `<!-- ai-tooling:begin -->` and `<!-- ai-tooling:end -->`. Generic routing:

| Task | Use | Avoid when |
|---|---|---|
| Explore / locate code | an explore subagent, symbol-search MCP, Read/Grep | you already know the file |
| Library/framework docs | a docs MCP | business-logic questions |
| Architecture, schema, API shape | architect agent + DB-change checklist | trivial edits |
| Backend / frontend code | implementer agent + the project's feature skill, **after the plan is approved** | unapproved or unresearched areas |
| Design, redesign, refine or review a UI | `flawless-ui-ux` (library `design-media`; link per project, run its `init` once) + the project's frontend skills | backend-only work, tiny copy edits |
| UI check on localhost | `agent-browser` CLI (own session) against the local gateway; **never Playwright** | production URLs |
| Tests | test-engineer **writes**, the parent **runs** | a subagent running suites |
| Review before commit | code-review skill/agent | before code exists |
| Debug | debugging skill; read logs first | guessing without evidence |
| Security | security reviewer + the project's security checklist | — |
| Server / prod data | read-only server/DB tooling; mutations only with approval of the **exact** SQL/command | any other mutation |
| Docs | ask first (§12) | unapproved |

Rules: never claim a tool is installed unless the inventory shows it; global and project items that overlap → record the choice; never install silently.

## 5. Architecture rules (layered backend)
Flow: **routers → services → repositories → models.**
1. **Routers** only wire HTTP: auth/permission dependency, DTO in/out, one service call. Role-prefixed routes (`/api/<role>/…`), common routes under `/api/auth`; role folders snake_case; never register routes on the app object directly.
2. **Services** are organised by functionality, not role. Every service function has a docstring: **what / who / required permissions**. One-way private imports are fine; circular imports are forbidden.
3. **Repositories** own ALL database access. Services never write raw SQL or call the session directly.
4. **DTOs:** one file per endpoint (`dto/<domain>/<Endpoint>.py`); shared `MessageResponse`/`ErrorResponse` at the root. Responses expose only what the client reads; sensitive fields are reviewed (§8).
5. **Models:** enums are `str, Enum` and stored by value; link tables for many-to-many (composite PK); optional 1:1, list 1:M; nullable "unlimited" columns default to `None` (a non-zero Python default overrides an explicit `None` at flush). Never change a column type without approval.
6. **Single source of truth for cross-cutting logic.** Permission resolution, data-scope ("lens") rules, passed-out/expiry logic, scoring maths, eligibility predicates each live in ONE function; everything else calls it. Never re-implement.
7. **Counters and money-like quantities** move only through a guarded single `UPDATE … WHERE balance + n <= limit` and every movement writes an append-only ledger row; invariant tests assert `sum(ledger) == counter`.
8. **Async ORM:** eager-load relationships before touching them (no lazy loads); `refresh` drops loaded relationships; pass load options to repository getters; never chain offset/limit on eager-loaded collections.
9. **Soft delete by default:** entities carry `status`/`deleted_at`/`deleted_by`; a global read filter hides deleted rows (raw/Core SQL is NOT filtered — use explicit predicates); deleted rows keep their unique values until purged; deletes with data take a `replacement_id` and re-point children in ONE transaction; every delete/restore/replace/purge writes an audit row. Only an explicit purge job hard-deletes (grace period).
10. **Third-party data:** read both key spellings when a client library snake-cases (`pkg.get("package_id") or pkg.get("packageId")`); investigate vendors from their collection/probe scripts before asking the user; use bounded `asyncio.gather` + semaphore where the vendor has no batch API.

## 6. Data, migrations and seeds
- **Seed/mock data has ONE source of truth.** History tables (growth, score bands, logins) are COUNTED from per-entity timelines by a simulator — never hand-write per-day numbers. Tests filter by mock ids only and clean up row-by-row; never drop all tables in tests.
- **Migrations:** the bootstrap module only creates types/tables/indexes. A release that needs a column or data move on a live table adds ONE idempotent, single-transaction, clearly named step called from the migration runner, and **removes it again** once the production checklist (read-only SQL) shows it applied. Destructive changes use expand/contract: ship the code first, drop the old object manually afterwards.
- A new UNIQUE constraint/index needs a friendly message in the error registry. A new field/model/enum value → ask whether to update mocks, field/relationship tests, the ER diagram, and run validation.
- Production data is touched by **read-only** inspection; mutation SQL needs the user's approval of that exact SQL. **Never delete rows on a server.**

## 7. Testing and verification
- **Cover it from the start (learned from escaped bugs):** every rule about who may see or do something, and every required-field or disabled-button rule, gets a test while it is built, not after someone notices. Cover the refused case and each combination of account type and permission (a wildcard permission combined with a restricted account type is its own case). Use data in the shape it is really stored in: a stub with a simpler shape hid a server crash. A check that walks every account also needs, per role, an invite with no profile row. A rule applied by several screens has one test file that lists all of them, so a new screen is added there. When a bug still escapes: write the failing test first, fix it, then add the lesson to this file.
- Run suites in the same environment as production-like runtime (the container). **Before any run, confirm the container holds the edited code** (bind-mount: compare file hashes host vs container; rebuild if different). A hot-reloading container must not see edits during seed/validate runs; wait for `healthy`.
- **Cadence:** targeted tests while iterating. The FULL suite and the end-to-end lifecycle validator are heavy: run them ONLY with the user's approval in the current conversation, once after the last change of a batch/phase, as separate commands (never chained), never killed mid-run, and never re-run once they passed. Run long commands in the background; investigate an outlier duration instead of re-running; docs-only/lint-only changes skip re-gating. Per-test timeout (120 s).
- **Output convention:** the runner prints ONE letter per test/check live (P/F/S/E) and writes the full verbose output to a git-ignored log. Wait for the end, read the log only for F/E, never re-run just to see a failure. Keep a "known failures" list.
- **Route coverage gate:** a lifecycle validator calls every public route (reviewed allowlist for exceptions), creates top-down, exercises features, deletes bottom-up and checks for residue. A new/changed route needs a call there; permission/DTO changes keep it 100% green.
- Frontend: lint + typecheck + production build; then a browser click-through on localhost for UI changes. Say plainly what was NOT verified (browser, prod-like data, migrations).

## 8. Security and production
- Production is **fail-closed**: real secret keys required, locked CORS, docs endpoints off, test/validate commands refused, destructive CLI paths demand a typed password/`YES` (never a password on a command line).
- Secrets only in git-ignored env files. Never log passwords, tokens, OTPs, request bodies or one-time/secret codes; log other users' emails masked; security-relevant actions emit an audit event (no values).
- Sessions: HttpOnly cookies, no tokens in `localStorage`, auth responses carry no tokens, revocation via token version. Throttle OTP/login, cap guesses, constant cooldowns; fail CLOSED when the throttle store is down for security gates.
- **The server is the authority; the UI only hides.** Scope/permission is computed in one place (§5.6). Out-of-scope = 404/403, never partial data.
- Sensitive values are masked in lists and revealed one row per call with an audit; exports that contain them are capped and audited. A **response-contract test** fails on any new sensitive-looking response field until it is reviewed in an allowlist.
- Verify third-party ownership claims via the third party (never trust user-typed handles); outbound calls have timeouts and retries in ONE layer; link URLs are allow-listed (http/https only).

## 9. Logging, errors, observability
- One module logger per file; the global handler logs each error ONCE (never log-and-re-raise); every response carries a request id; services/repositories are auto-instrumented; slow requests are traced.
- User-facing text for known failures (unique violations, throttles) comes from a registry, not ad-hoc strings. Email/SMS goes only through the single messaging service (budgets, fallbacks, send logs).

## 10. API design, performance and data access
Performance is a requirement: assess it for every feature and implement what is relevant — paginated APIs (keyset for large sets), server-side search with a debounced client, selective columns, indexes for measured/common queries, N+1 prevention, connection pooling, Redis/browser caching (cache keys include every filter), background jobs for slow work (return a `job_id`, stream progress over SSE), parallel independent requests with bounded concurrency, external-call timeouts, skeleton loading, lazy images (WEBP/AVIF), code splitting, list virtualization, compression, self-hosted limited fonts, real-user monitoring. **Measure, document the bottleneck, do not add speculative infrastructure; preserve correctness and security.**
- Filters and their options come from the backend (`metadata.filter_options`); never rebuild a filter cascade on the client. Dashboards narrow, never widen, the caller's scope.
- Use ids (`degree_id`), never free-text names, as relations. Counts shown to users are derived, not stored twice; one predicate serves both queueing and counting.

## 11. Frontend
- **Two layers.** UI (renders, owns no I/O): `components/ui` atoms, shared widgets, pages that compose them. Frontend-backend layer (everything that talks to the server, waits, caches, guards): `api/` (the ONLY server calls), `hooks/`, `contexts/`, `utils/`. Keep them apart.
- **API files:** named `async function`, one per endpoint, `// VERB /path` comment, `return response.data`, no try/catch, no toast (one axios interceptor shows errors). **DTO types mirror backend DTOs exactly** (snake_case, header comment naming the source).
- **Page contract:** state that a user would refresh/share lives in the **URL** (page, search, every filter, tab) via one hook; server-paged lists via one paged-list hook (cache key = every filter except page/search); search debounced into the URL; mutations: `await api` → toast → patch/refetch; empty `catch` with a comment; effects that await guard with a `cancelled` flag and clean up timers/listeners.
- **Screen anatomy:** header (icon tile + title + subtitle + primary action) → optional stat row → filter card (search, selects, "Clear" only when active) → data table + pagination → modals. Mutations happen in a **modal**, never inline. Without the permission, a page, tab, button or **sidebar/menu entry is not rendered** (never "disabled with a tooltip"), by the same rule the server enforces.
- **States:** first load = skeleton shaped like the content; empty = muted icon + one sentence; error = toast only; validation = toast before the call; busy buttons disabled until the promise settles; crash = error boundary.
- **Design system:** tokens as CSS variables (light + dark), never hard-coded hex; one icon library; one motion library (reduced-motion safe); one font stack; consistent radius/spacing scale; domain colours (levels, statuses) only from one util. Every table header sortable (URL-backed, server allow-listed columns). Mobile-first, keyboard-accessible, `aria-label` on icon-only buttons. New screens copy the closest existing page; record conventions in a `FRONTEND.md`.
- **Hierarchies** are parent-first selects; a child is disabled until its parent is chosen and cleared when the parent changes. Display strings never hard-code a domain word that differs between segments; read it from a label helper.
- **Demo mode** (if the product has one): a URL prefix switches router basename, API prefix and storage keys; the middleware makes every write `403 view_only` except an allowlist; destructive controls are not rendered.

## 12. Documentation
- Docs (guides, READMEs, this file) are updated **only with approval**. Keep: a README per folder, numbered flow guides with a mermaid diagram, an ER diagram that stays in sync with the models (validate every mermaid edit), generated API docs that are **never hand-edited**, `PLAN.md`/`TODO.md` for the active effort.
- Keep this instruction file short: rules here, explanations in docs. Reference docs with **when** to read them (a `Read this | When | Why` table), never `@`-import them; safety rules stay in the loaded file. Remove a rule when the code enforces it.

## 13. Git, releases and dangerous operations

**CP flow:** when explicitly asked for `cp`, begin on private `local`, commit
there, copy the approved commit to `main` with cherry-pick, push only `main`,
then switch back to `local`. Never publish `local` or leave the checkout on
`main` after pushing.
- **Never** `commit`, `push`, `tag`, publish a release or bump a version unless explicitly asked in the current conversation; approval does not carry over. When asked to commit, stage everything that belongs to the change (including the user's own edits and deletions) and use a message that explains why.
- **No scratch files in commits** (run logs, `*.out`, `*.tmp`, `*.bak`, test/validate logs, caches); check the staged diff before committing.
- **Confirmation-gated:** deploys, restores, schema/data migrations, any delete, `drop_all`/`TRUNCATE`/`DROP`, force-push, volume wipes, secret/env edits, production or server access. Recommended hooks: (a) a shell hook that asks before destructive commands (`git reset --hard`, `git clean`, force-push, `docker … prune`, `down -v`, `TRUNCATE`, `DROP TABLE`, `DELETE FROM`, restore commands); (b) a hook that blocks `git commit`/`push` while temp files are present.
- If the container daemon is down, stop and ask. Use `127.0.0.1` rather than `localhost` on Windows. Never mutate a production stack from a dev session.

## 14. The agent environment (`~/.agents`)
`~/.agents` is the **single source of truth** for reusable skills; harnesses see it through links or native discovery. Global skills live in `skills/`; skills that are off globally live in `library/<group>/<name>`. A project that needs one links to it (`scripts/link-skill.sh <name> <project>/.claude/skills`) and never keeps its own copy.

| Path | Purpose |
|---|---|
| `skills/<name>/SKILL.md` | reusable skills (third-party ones installed with `npx skills add <owner/repo> -g -s <name>`; lock file `.skill-lock.json`) |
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

## 15. New-project checklist
1. Run `/init-playbook` for a lean `CLAUDE.md` (or copy this file as `AGENTS.md` and fill §P). 2. Create `PLAN.md`/`TODO.md` for the first feature (§3). 3. Add the destructive-command and temp-file hooks (§13). 4. Make test/validate runners print P/F + log files (§7). 5. Add a response-contract test and an error registry early (§8, §9). 6. Link only the skills you need into your harness (`link-skill.sh`) and the commands folder (`link-commands.sh`). 7. Commit nothing until asked.
