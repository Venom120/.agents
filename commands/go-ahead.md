---
description: "Implement approved work end to end: a Spec Kit feature whose tasks.md is written (main use), or a root plan.md/todo.md. Then test, validate and summarize. No commits."
argument-hint: "[spec number or path | plan] [extra instructions]"
---

The user has already planned this work and approves implementation. Execute it end to end. Keep token usage minimal throughout.

Extra instructions from the user (may be empty): $ARGUMENTS

## 1. Pick the work (cheap)
**Spec Kit** (the repo has `.specify/` or `specs/*/`), unless the arguments say `plan`:
1. A spec named in the arguments (number, slug or path) wins.
2. Else the active feature: `feature_directory` in `.specify/feature.json`.
3. If that has no unchecked task in `tasks.md`, or two folders share the number given, list the `specs/*/tasks.md` that do have unchecked tasks (with counts) and ask which one.
- The chosen feature has no `tasks.md`: stop and name the missing step (`/speckit-plan`, then `/speckit-tasks`). Don't write the artefacts yourself or silently switch to another plan.
- If the choice differs from `.specify/feature.json`, point `feature_directory` at it and say so, so the Spec Kit scripts read the right folder.
- If a root `plan.md` also has open items, mention it in one line; Spec Kit still goes first.

**Plan file** (no Spec Kit work, or `plan` asked): read root `plan.md` (case-insensitive) and `todo.md` if present.

Nothing with open work: stop and tell the user.

## 2. Load context
- If `graphify-out/` exists, query it (graphify skill / `graphify-out/GRAPH_REPORT.md`) instead of broad reads. Otherwise targeted Grep/Glob and only the line ranges you need. No subagents unless a phase clearly needs one.
- Resume from the first unchecked task or incomplete phase. If earlier checked tasks are clearly missing from the code, ask.

## 3. Pre-flight check (once, before coding)
Skim all remaining work against the codebase. For Spec Kit, also check `tasks.md` against `spec.md` and `plan.md`. On a caveat, ambiguity, conflict between the documents, plan/code mismatch, missing dependency or risky/irreversible step, STOP and ask concise questions with AskUserQuestion (recommended option first). Do not guess on anything that changes behavior or scope.

## 4. Implement
- **Spec Kit:** invoke the `speckit-implement` skill and follow it (its checklist gate, docs, task order, `[P]` markers, hooks). If it is not installed, work through `tasks.md` in order using `spec.md`, `plan.md` and any `data-model.md`, `contracts/`, `research.md`, `quickstart.md`. The rules in this command override it where they differ (tests, commits, installs), including any hook that would commit.
- **Plan file:** phase by phase.
- Either way: exactly what is written, matching existing code style, no extra scope. On a mid-way discrepancy, pause and ask.
- Add or update tests and validations (schemas, lint, type checks, input validation) if the project has a setup. No new test framework.
- Mark each item done as soon as it really is: `[X]` in `tasks.md`, or the plan/todo file's own convention. A task that was skipped, failed or waits on approval (full suite, deploy, manual check) stays unchecked.
- Continue to the next phase without waiting unless blocked.

## 5. Tests (only at the end)
- Run NO tests until all implementation of the spec (or plan) is written: not after an edit, a task or a phase. This overrides TDD "see it fail" steps, phase checkpoints and "validation" steps in `speckit-implement`, the plan or other skills, and tasks that say to run tests mid-way. Still write the test tasks in order; leave "run tests" tasks unchecked, carry on with later phases, and tick them after the final run. Tell any subagent the same.
- Then run, once, only the tests added or touched by this work (including those the "run tests" tasks name, short of the full suite). On failure: fix, re-run ONLY those. Repeat until green.
- The full suite and the validator/lifecycle check are HEAVY: run them ONLY when the user approves in this conversation, even if a task lists them. Never re-run one that already passed for this batch, never kill one mid-run (it leaks rows).
- Never chain a test suite and a validator in ONE command (no `;`, `&&` or pipes): run tests alone, fix every failure, then start the validator separately.
- If a failure reveals a plan/design problem rather than a bug, ask.

## 6. Validations
Run type check, lint and build/schema checks scoped to changed files/packages where supported. Fix, re-run only the failed ones, repeat until clean.

## 7. Hard rules
- NEVER `git commit`, `git push`, tag, create/publish branches, bump versions, or install/update plugins. Leave changes uncommitted.
- Don't touch downstream docs, docstrings or guides yet (updating task checkboxes is fine).
- Never loosen or delete tests/validations to make them pass.

## 8. Final report (short)
- Max ~6 bullets of what was implemented, in plain non-technical language, no jargon or file names.
- One line for the feature worked on and tasks done / left (with why).
- One line if anything was skipped, failed or needs attention.
- Then ask: "Want me to update downstream docs, docstrings, guides, etc.?" For Spec Kit with nothing left, also offer `/speckit-converge`.
