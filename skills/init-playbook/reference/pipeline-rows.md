# Pipeline row candidates (add a row only when the repo has that task type and the skill is installed, or in `~/.agents/library` and the user approves linking it)

| Task type | Skills, in order | Notes |
|---|---|---|
| Create, redesign, refine or review a UI (web, mobile, desktop) | `flawless-ui-ux` (library: `design-media/flawless-ui-ux`), then the repo's own frontend skills (`frontend-ui-engineering`, `better-ui`, `web-design-guidelines`) | First use in a project: run `flawless-ui-ux init` (a guided conversation that records product context); ask before it runs. Review mode only reports; it never edits. Overlaps `impeccable` and `better-ui`: keep both rows only if the user wants both, and say which leads. |
