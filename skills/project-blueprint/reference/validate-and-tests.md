# Validation and tests

## Validator (lifecycle script, runs against a live local stack)
Order is fixed:
1. **Top-down create**: highest role first (admin -> ... -> end user), each creating the level below. No roles? Create parents before children.
2. **Horizontal features**: with that world in place, exercise each feature across roles (lists, filters, exports, permission refusals).
3. **Bottom-up delete**: remove in reverse order; finish with a residue check (nothing left behind).
- Strict route gate: every route in the OpenAPI is called, except a reviewed allowlist.
- Only test identities (reserved example domain); no real email or third-party calls.
- A killed run leaks rows; keep a `sweep_stale` cleanup.

## Test cadence
- While iterating: only scoped tests for touched files (`pytest <files>` / `vitest <files>`).
- Once per batch, after the last code change: the full suite, alone, in the background; read only its log on failure.
- Then the validator, as a separate command, never chained with the suite.
- Never run the full gates without the user's approval; never kill one mid-run.
- Docs-only or lint-only change: no full gate.

## Data for tests
- Small fixtures: created at the start, removed in a `finally`.
- Bulk/demo layer: loaded on demand, never by the test run.
- Use data in the shape it is really stored in (a simplified stub hid a crash once).
- Bug escaped: failing test first, then the fix, then add the lesson to the rules.
