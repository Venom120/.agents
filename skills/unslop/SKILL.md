---
name: unslop
description: Find AI-slop in this repo's frontend and fix it at the size you choose (surgical, broader, ambitious).
argument-hint: "[folder or page]  (default: the whole frontend)"
disable-model-invocation: true
---

# unslop

Target: `$ARGUMENTS` (empty = every frontend component in the current repo). Read-only until step 4.

## 1. Learn the intent
Find the frontend (components, pages, styles, theme/Tailwind config). Read `DESIGN.md`,
`FRONTEND.md`, design tokens and anything in this skill's `examples/`. What they require is
**deliberate**, not slop.
Done when: every frontend folder is listed and the design rules are noted (or "none found").

## 2. Scan
- If `~/.claude/skills/impeccable/scripts/impeccable` exists: `<it> detect --json <target>`.
- Work through every row of [`checklist.md`](checklist.md): search its pattern, then open the
  hits. A pattern only finds candidates; read the markup before calling it slop.
- Rows marked *look* need the rendered page: use `agent-browser` on localhost if the app is
  running; ask before starting it.

Done when: each checklist row has hits or "none", and unseen *look* rows say "not rendered".

## 3. Report
One table: item, `file:line`, evidence, verdict (**slop** / **likely deliberate**, with why),
proposed fix. Then counts per item, and anything slop-like that no row covers.

## 4. Ask (and wait)
Which findings to fix, and the change size, with your recommendation:

| Size | Changes |
|---|---|
| **Surgical** | only the flagged lines; layout and look stay |
| **Broader** | flagged items plus the components around them: hierarchy, spacing, shared styles |
| **Ambitious** | a new visual direction: propose it first (use `impeccable`), build it only after a yes |

## 5. Fix
Change only what was approved, through shared components and tokens where they exist. Replace
slop with a specific choice or remove it; never swap in another checklist item. Missing facts
(a statistic, a testimonial): remove the block or leave `{{your number}}` and say so.

## 6. Grade your own work
Do not report done until every line passes, or say which failed:
- [ ] Rescan: no approved finding remains, and no new checklist hit appeared.
- [ ] The project's lint, typecheck and build pass (targeted tests for touched components).
- [ ] Changed pages checked in `agent-browser` at desktop and phone width, or "not verified".
- [ ] No behaviour, route, permission or data change.
- [ ] Report lists changed files, kept items and why. Nothing committed.

## When the user says a result is wrong
Change one line in `checklist.md` or this file, show it, and apply it after a yes.
