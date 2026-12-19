---
name: revamp-frontend
description: Run an approval-gated, reference-led frontend redesign or polish workflow in any framework or AI harness. Use when users ask to revamp, redesign, modernize, animate, or visually improve an existing frontend using design references, component libraries, or motion packages.
argument-hint: "[folder]"
---

# Revamp Frontend

Use this as a harness-agnostic workflow, not as permission to edit. Adapt to the current framework, tools, project rules, and user constraints. The user must see and approve a concrete change proposal before implementation.

## Target folder

Arguments: $ARGUMENTS

A folder path in the arguments (for example `/revamp-frontend E:\optivators\frontend`) is the target. Inspect, audit and edit only that folder and its subfolders, and run the motion audit with that path, quoted. You may read project files outside it (such as `package.json` or theme config) for context; ask before changing any of them. If the folder does not exist, say so and stop. With no folder given, use the current project's frontend and name it in the proposal.

## Approval contract

- Keep the user informed at each decision gate: state the evidence, recommendation, alternatives, risks, and next action.
- Separate read-only inspection/research from code edits, dependency changes, remote service setup, asset acquisition, and deployment.
- Before editing, present a scoped proposal naming the target surfaces, expected behavior/visual changes, files or areas likely to change, dependencies, verification, and rollback approach. Wait for explicit approval.
- Approval applies only to the described scope. Approval to edit does not authorize installing packages, configuring MCP, signing in, uploading code/assets, downloading assets, spending money, or deploying; ask separately for each such external side effect.
- If approval is partial, implement only the approved part. If the user declines or a source/license/requirement is unresolved, stop at that gate and report what is known.
- Do not commit, push, publish, or deploy unless the user explicitly requests that action.

## Mandatory motion rules

Every revamp applies all 10 rules to every component and page in scope. They are requirements, not options: list them in the proposal (approval is still needed before editing). Where a rule has no matching element, report it as "not applicable". Code recipes are in [the motion recipes](references/motion-rules.md); read them before implementing.

1. **Entrances:** never scale from 0; start at `scale(0.97)` with a fade.
2. **Press:** buttons scale to `0.97` while pressed.
3. **Wrong password / rejected input:** shake as well as turn red, with a text message.
4. **Steppers:** slide in the direction of travel (forward vs back), never a plain fade.
5. **Accordions:** open and close smoothly to `height: auto` (`interpolate-size: allow-keywords`, with a fallback); no snapping.
6. **Position:** animate `transform`, never `top` / `left` / `right` / `bottom`.
7. **Theme switch:** turn transitions off during the switch.
8. **Tooltips:** delay only the first; adjacent ones open instantly.
9. **Flick / drag release:** use a spring that keeps the pointer's velocity, not a fixed-duration transition.
10. **Overdrag:** past the end of a carousel or sheet, add rubber-band resistance.

`prefers-reduced-motion` wins over these: drop the movement, keep colour, text and state changes. A rule that needs a new package still needs dependency approval; the recipes need none.

**File limit:** touch at most 200 component and page files (styles included) in one revamp. If more need changes, propose batches of up to 200, finish and verify one, then ask before starting the next.

## Workflow

### 1. Understand the task

Identify the user outcome, audience, target pages/components, must-keep behavior, visual direction, constraints, and desired scope. Ask only questions whose answers change the recommendation. If a safe assumption is sufficient, label it in the proposal rather than silently treating it as fact.

If the user asked only for ideas, research, or a plan, stop at that deliverable; do not start implementation.

### 2. Establish the baseline

Inspect the repository's instructions, working-tree changes, relevant routes/components, styling system, assets, dependencies, and focused test/build commands. Read only the files needed to understand the target. Preserve unrelated work and existing project conventions.

Run the motion audit (`python <this skill's folder>/scripts/motion_audit.py "<target folder>"`, read-only; it includes all subfolders except dependency, build and hidden ones) to find files that break the motion rules. It reads at most 200 files per run; `--offset 200` reads the next batch. Its results are heuristics: confirm each in the code, and check rules it cannot see by hand.

Record the current visual/behavioral baseline when browser or screenshot tools are available. Note existing defects separately so they are not attributed to the proposed change.

### 3. Research suitable references

Read [the source and package catalog](references/source-catalog.md) before using its named resources. Select only sources relevant to the request; they are options, not mandatory dependencies.

Use user-provided references and official documentation first. Separate:

- visual inspiration from reusable source code;
- an open-source repository license from the license of a particular asset/component;
- free browsing/search from free code retrieval, hosted generation, commercial use, or unlimited usage;
- confirmed facts from assumptions and unverified source names.

Record the source URL, date checked, what it supports, and any license, pricing, privacy, compatibility, or attribution caveat that affects the recommendation. Recheck time-sensitive terms at the point they matter. Never invent a URL, license, quota, or integration capability.

Do not copy a reference's branding, proprietary text, imagery, or exact page composition. Translate useful hierarchy, interaction, motion, and component ideas into the target product's own content and design system.

### 4. Present a design proposal and wait

Before any code edit, show a concise proposal containing:

1. **Recommendation** — the selected direction and why it fits the user's goal.
2. **Alternatives** — at least one reasonable alternative when a meaningful trade-off exists.
3. **Scope** — target pages/components and expected visual and behavioral changes.
4. **Reference mapping** — which research informed which proposed element; distinguish visual inspiration from code to be reused.
5. **Implementation impact** — likely files/areas, dependencies, compatibility, performance, accessibility, responsive behavior, and fallback/reduced-motion approach.
6. **Risks and verification** — license/privacy/cost uncertainties, tests, and visual checks.

Ask for approval in the current harness's normal interaction style. A numbered choice or explicit “approve / change / decline” prompt is suitable. Do not interpret silence, prior approval for research, or a broad desire to “make it better” as approval to edit.

### 5. Implement in approved slices

After approval, implement the smallest complete slice that delivers the agreed outcome. Reuse the project's components, tokens, layout conventions, and installed packages before adding abstractions or dependencies. Keep each slice reviewable and working.

Use packages only when they solve an identified need:

- Prefer the project's existing animation system; add GSAP or Lenis only when the proposal explains why and the user approves the dependency change.
- Treat Lenis as an optional scroll layer, not a requirement for a premium feel. Preserve native navigation, anchors, sticky behavior, keyboard scrolling, nested scrollers, and reduced-motion behavior.
- Treat React Bits as source to inspect and adapt, not a blind paste. Check component dependencies, license, accessibility, performance, responsive behavior, and reduced-motion support.
- Treat 21st.dev MCP as a remote service. Do not configure it, use an API key, or send project code/context to it without explicit approval. Review each selected component's own license and dependencies.

After each approved slice, report what changed and the targeted verification result before widening scope. If new evidence implies a materially different approach, pause and present a revised proposal.

### 6. Verify and hand off

Run the smallest relevant tests, type checks, lint, and build available in the project. When browser validation is available, check the actual rendered target at relevant mobile and desktop sizes, interaction states, keyboard use, reduced motion, and console/network errors. Verify the requested behavior directly, not just a build proxy.

Re-run the motion audit, then check each of the 10 motion rules in the rendered app. A clean audit does not prove a rule is met.

Report:

- each motion rule as met, not applicable, or unmet (with the reason);
- files/surfaces changed;
- checks run and their outcomes;
- baseline failures or warnings left untouched;
- anything not verified;
- remaining decisions and the next approval gate.

Leave the work uncommitted unless asked. Do not claim a visual, accessibility, performance, or licensing check passed if it was not run.

