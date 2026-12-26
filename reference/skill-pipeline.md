# Skill pipeline (global)

How any project picks skills, plans and routes work. `init-playbook` copies the
rows that fit a project into its own `skill-pipeline.md`.

## 2. Workflow (every non-trivial task)
1. **Understand** — read this file, the folder README, the matching guide, then the code. Trace the whole flow before editing.
2. **Match** — invoke the matching skills from the project's skill pipeline, then pick agents/MCPs from the capability table below. If none fits, search for a skill and **ask before installing**.
3. **Plan** — steps, files, risks, verification. Independent steps → parallel subagents, **one folder/area per subagent**; research before implement; never send an implementer in cold.
4. **Approve** — present the plan; wait for the go-ahead on anything major or ambiguous.
5. **Implement** — compile/typecheck each file after editing; follow the surrounding code's idiom, naming and comment density.
6. **Verify** — run the project's real checks; fix root causes, not symptoms (grep every caller of what you change).
7. **Review & report** — review the diff; then summarise (what / verified / risks); ask about docs.

**Task routing — Spec Kit vs EGM:** before any implementation work, size the change. Small/medium tasks with limited blast radius → suggest Spec Kit: in the target project run `specify init <project> --integration opencode` once, then `/speckit-constitution`, `/speckit-specify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-implement`, `/speckit-converge` (one at a time, reviewing each). Complex work with a large blast radius → EGM only (`/egm-*` skills, planning pipeline above); do not substitute Spec Kit for it. This does not replace the approval gates or the `PLAN.md`/`TODO.md`.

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
The skills/commands/MCP servers you actually have live in `~/.agents` (see `~/.agents/.agents/AGENTS.md`); `/init-playbook` writes this project's real map to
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
| Docs | ask first | unapproved |

Rules: never claim a tool is installed unless the inventory shows it; global and project items that overlap → record the choice; never install silently.
