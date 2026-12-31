---
description: Commit and push via this repo's CP flow — commit on private `local`, cherry-pick approved commit(s) to `main`, push only `main`, switch back to `local`. Invoking /cp counts as explicitly asking for `cp`.
---

Run the repository's **CP flow** exactly as documented in `.agents/AGENTS.md` ("Git, releases and dangerous operations"), `SETUP.md` §5 ("Source and branch safety"), and `README.md` ("Branch workflow"):

1. **Start on `local`.** If not already on `local`, switch to it. `local` is private and is **never pushed**; `main` is the sanitized public branch. Never publish `local`, never merge `local` into `main`, never commit on `main`.
2. **Inspect and refresh before committing.** Review `git status` and `git diff`, including recursive submodule worktrees; preserve all existing changes. Synchronize and initialize submodules, then advance them to their latest configured upstream commits:
   ```sh
   git submodule sync --recursive
   git submodule update --init --recursive
   git submodule update --remote --recursive
   ```
   Review `git submodule status --recursive` and `git diff --submodule=log` so every intended submodule pointer update is included. A parent commit records submodule gitlinks, not uncommitted files inside a submodule; stop and resolve any dirty submodule rather than losing or silently omitting its changes. No scratch files in commits (run logs, `*.out`, `*.tmp`, `*.bak`, test/validate logs, caches). Check for secrets (`git diff --staged | grep -i "password\|secret\|api_key\|token"`). `main` must not contain credentials, personal contact information, machine-specific paths, generated manifests, or local cleanup reports. Stop and ask on anything ambiguous or dangerous; nothing irreversible without explicit approval.
3. **Commit on `local`.** Stage all changes that belong to the requested work, including the user's edits and deletions and reviewed submodule gitlink updates. Do not leave intended changes behind. One logical change per commit; message explains *why* (`<type>: <short description>` + optional body). Run the project's relevant checks first.
4. **Copy the approved commit(s) to `main`.** Switch to `main`, `git cherry-pick` the approved local commit(s). Stop and ask on conflicts; never silently re-resolve.
5. **Push only `main`.** `git push origin main`. Never push `local`. No force-push.
6. **Switch back to `local` immediately.** Never leave the checkout on `main`. Verify with `git status`.
7. **Report honestly:** what changed, what was verified, what failed (with output), what was skipped, remaining risks.

Extra instructions from the user (may be empty): $ARGUMENTS
