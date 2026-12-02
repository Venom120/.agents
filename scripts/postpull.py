#!/usr/bin/env python3
"""Sync the private `local` branch from `main`, then re-sync harness links.

Run by the tracked hooks in .githooks (post-merge, post-rewrite) once installed:

    python scripts/postpull.py --install      # one time per clone: enable the hooks, run once
    python scripts/postpull.py                # manually refresh local from origin/main

Steps: stash uncommitted work -> update `main` -> merge `main` into `local` (created
from `main` on a fresh clone) -> init submodules -> scripts/sync.py --apply -> restore
the stash. Nothing is ever pushed. Harness choices come from sync.py (asked once).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = "AGENTS_POSTPULL"  # our own checkout and merge fire hooks again


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def out(*args: str) -> str:
    return git(*args).stdout.strip()


def has_ref(ref: str) -> bool:
    return git("show-ref", "--verify", "--quiet", ref).returncode == 0


def say(message: str) -> None:
    print(f"[postpull] {message}", flush=True)


def install() -> None:
    git("config", "core.hooksPath", ".githooks")
    say("hooks enabled (core.hooksPath=.githooks)")


def prepare_local() -> bool:
    """Create `local` from `main` if needed and ensure it has no upstream."""
    if not has_ref("refs/heads/local"):
        base = "refs/heads/main" if has_ref("refs/heads/main") else "refs/remotes/origin/main"
        if has_ref(base):
            git("branch", "local", base)
            say("created private branch local from main")
    if has_ref("refs/heads/local"):
        upstream = git("rev-parse", "--abbrev-ref", "local@{upstream}")
        if upstream.returncode == 0:
            removed = git("branch", "--unset-upstream", "local")
            if removed.returncode != 0:
                say(f"could not remove upstream from private branch local: {removed.stderr.strip()}")
                return False
            say("removed upstream tracking from private branch local")
    return True


def run(skip_submodules: bool, skip_sync: bool) -> int:
    if os.environ.get(GUARD):
        return 0
    os.environ[GUARD] = "1"
    branch = out("symbolic-ref", "--short", "-q", "HEAD")
    if not branch:
        say("detached HEAD, nothing to do")
        return 0

    stashed = False
    if out("status", "--porcelain", "--untracked-files=all"):
        stash = git("stash", "push", "--include-untracked", "-m", f"agents-postpull {time.strftime('%Y-%m-%d %H:%M:%S')}")
        stashed = stash.returncode == 0 and "No local changes" not in stash.stdout
        if stashed:
            say("uncommitted changes stashed, they are restored at the end")
        elif stash.returncode != 0:
            say(f"could not stash uncommitted changes, leaving branches alone: {stash.stderr.strip()}")
            return 1

    code = 0
    try:
        if not prepare_local():
            code = 1
        if code == 0 and branch != "main" and has_ref("refs/remotes/origin/main"):
            git("fetch", "origin", "main:main")  # fast-forward only; fails quietly if main diverged
        if code == 0 and has_ref("refs/heads/local"):
            if out("symbolic-ref", "--short", "-q", "HEAD") != "local":
                moved = git("checkout", "local")
                if moved.returncode != 0:
                    say(f"cannot switch to local: {moved.stderr.strip()}")
                    code = 1
            if code == 0 and has_ref("refs/heads/main") and git("merge-base", "--is-ancestor", "main", "local").returncode != 0:
                merged = git("merge", "--no-edit", "main")
                if merged.returncode != 0:
                    git("merge", "--abort")
                    say("merging main into local conflicts; aborted, resolve it by hand: git merge main")
                    code = 1
                else:
                    say("merged main into local")
    finally:
        if stashed:
            popped = git("stash", "pop")
            if popped.returncode != 0:
                say("could not restore the stash cleanly; your changes are kept: git stash list")
                code = 1
            else:
                say("uncommitted changes restored")

    if git("config", "--bool", "agents.submodules").stdout.strip() == "false":
        skip_submodules = True  # opt out of the download: git config agents.submodules false
    if not skip_submodules and (ROOT / ".gitmodules").exists():
        say("updating submodules (can take a while the first time)")
        if git("submodule", "update", "--init", "--recursive").returncode != 0:
            say("some submodules failed to update; nested skills may be missing")
    if not skip_sync:
        synced = subprocess.run([sys.executable, str(ROOT / "scripts" / "sync.py"), "--apply"], cwd=ROOT)
        if synced.returncode not in (0, 3):  # 3 = a harness choice is still needed, already printed
            code = 1
    return code


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--install", action="store_true", help="enable the tracked hooks for this clone, then run once")
    parser.add_argument("--no-submodules", action="store_true")
    parser.add_argument("--no-sync", action="store_true")
    args = parser.parse_args()
    if args.install:
        install()
    return run(args.no_submodules, args.no_sync)


if __name__ == "__main__":
    raise SystemExit(main())
