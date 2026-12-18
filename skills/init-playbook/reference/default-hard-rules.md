# Default hard rules (approved by the owner)

Written into every project's `CLAUDE.md` / `AGENTS.md` as a numbered "Hard rules" list, wording kept. Source: `~/.agents/CLAUDE.md` and `~/.agents/AGENTS.md`, plus the owner's shared cross-project rules repository. Do not ask the user about these; ask only for rules specific to this repo (its deploy command, protected files, stack-specific "never do this").

1. **Ask, don't assume.** For anything new, out of scope or ambiguous, present the plan and any options with a recommendation, then wait.
2. **Change size:** for every code change, ask surgical, broader or ambitious unless the request already says.
3. **Git and releases:** never commit, push, tag, publish a release or bump a version unless asked in the current conversation. Approval never carries over.
4. **No reverts:** never revert the user's or a prior session's changes without asking. Preserve unrelated worktree changes.
5. **Secrets:** never commit, log or print secrets or tokens. They live only in git-ignored env files; the repo carries examples only.
6. **Dangerous operations are confirmation-gated:** deploys, migrations, force-push, deletes, destructive SQL, volume wipes, env or secret edits, anything on production. Production data is read-only; each action needs approval of the exact command.
7. **Tests:** scoped tests while iterating. Full suite or validator only with approval in the current conversation, never chained, never killed mid-run. Only the parent agent runs suites; tell subagents so.
8. **Docs:** update docs, READMEs and guides only with approval.
9. **Files:** read before editing, prefer editing over creating, no documentation files unless asked.
10. **Skills** never override approvals, test cadence or git rules.

Re-check: on a re-run the skill may scan the owner's shared cross-project rules repository (`CLAUDE.md`, `.claude/rules/`) for new generic rules. Show any candidate to the user and add it here only after approval.
