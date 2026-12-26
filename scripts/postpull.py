#!/usr/bin/env python3
"""Copy what is new on `main` into the private `local` branch, then re-sync harness links.

Run by the tracked hooks in .githooks (a `git pull` on main) once installed:

    python scripts/postpull.py --install      # one time per clone: enable the hooks, run once
    python scripts/postpull.py                # from local: fetch origin/main and copy it

Steps: update `main` -> when it has something new, set uncommitted changes to tracked files
aside (git stash), copy it into `local` (merge if the two share history, else cherry-pick; `local`
is created from `main` on a fresh clone) -> put the changes back -> init submodules ->
scripts/sync.py --apply.
Ends on `local`. Untracked files are left alone. Nothing is ever pushed.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = "AGENTS_POSTPULL"  # our own checkout and merge fire hooks again
MARK = "refs/agents/synced-main"  # last main commit cherry-picked into local
GENERATED = ["INDEX.md"]  # sync.py rewrites these, so a local edit is never worth keeping
stashed = False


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


def changed() -> str:
    return git("status", "--porcelain", "--untracked-files=no", "--ignore-submodules").stdout.rstrip()


def force_local() -> bool:
    """Switch to a clean local, keeping uncommitted changes to tracked files in a stash."""
    global stashed
    for path in GENERATED:
        git("checkout", "-q", "--", path)
    if changed():
        say(f"setting uncommitted changes aside:\n{changed()}")
        done = git("stash", "push", "-q", "-m", "postpull")
        if done.returncode != 0:
            say(f"cannot stash them, nothing updated: {done.stderr.strip()}")
            return False
        stashed = True
    done = git("checkout", "local")
    if done.returncode != 0:
        say(f"cannot switch to local: {done.stderr.strip()}")
        return False
    return True


def restore() -> int:
    """Put the stashed changes back. On a clash, keep them in the stash and leave a clean tree."""
    global stashed
    if not stashed:
        return 0
    stashed = False
    if git("stash", "pop", "-q").returncode == 0:
        say("your uncommitted changes are back")
        return 0
    git("reset", "--hard", "-q")
    say("your changes clash with the update; they are safe in the stash: git stash pop, then fix the files")
    return 1


def is_ancestor(old: str, new: str) -> bool:
    return git("merge-base", "--is-ancestor", old, new).returncode == 0


def copy_main(before: str) -> int:
    """Bring what is new on main into local. `before` is main's tip before this update."""
    if git("merge-base", "main", "local").returncode == 0:
        if is_ancestor("main", "local"):
            return 0
        if not force_local():
            return 1
        if git("merge", "--no-edit", "main").returncode != 0:
            git("merge", "--abort")
            say("merging main into local conflicts; aborted, resolve it by hand: git merge main")
            return 1
        say("merged main into local")
        return 0

    # main is a separate public history, which git cannot merge: cherry-pick the new commits.
    # ponytail: conflict fixes made inside a merge commit on main are not copied.
    base = out("rev-parse", "-q", "--verify", MARK) or before
    if not is_ancestor(base, "main"):
        git("update-ref", MARK, "main")
        say("main was rewritten, nothing copied; compare the branches by hand: git diff local main")
        return 1
    git("update-ref", MARK, base)  # if a pick fails, the next run starts here again
    new = [line[2:] for line in out("cherry", "local", "main", base).splitlines() if line.startswith("+ ")]
    if new:
        if not force_local():
            return 1
        for commit in new:
            if git("cherry-pick", commit).returncode == 0:
                continue
            if out("rev-parse", "-q", "--verify", "CHERRY_PICK_HEAD") and not changed():
                git("cherry-pick", "--skip")  # local already has this change
                continue
            git("cherry-pick", "--abort")
            say(f"main commit {commit[:7]} conflicts with local; stopped there. Copy it and any later "
                f"ones by hand, then run: git update-ref {MARK} main")
            return 1
        say(f"copied {len(new)} commit(s) from main into local")
    git("update-ref", MARK, "main")
    return 0


def run(skip_submodules: bool, skip_sync: bool) -> int:
    if os.environ.get(GUARD):
        return 0
    os.environ[GUARD] = "1"
    branch = out("symbolic-ref", "--short", "-q", "HEAD")
    if not branch:
        say("detached HEAD, nothing to do")
        return 0
    if not prepare_local():
        return 1
    if not out("config", "user.email"):  # merge and stash need a name; a new user has none
        for role in ("AUTHOR", "COMMITTER"):
            os.environ.setdefault(f"GIT_{role}_NAME", "agents-setup")
            os.environ.setdefault(f"GIT_{role}_EMAIL", "agents-setup@localhost")

    # Where main was before this update: ORIG_HEAD after a pull on main, else main right now.
    before = out("rev-parse", "-q", "--verify", "ORIG_HEAD") if branch == "main" else ""
    if not before or not is_ancestor(before, "main"):
        before = out("rev-parse", "-q", "--verify", "main")
    if branch != "main" and has_ref("refs/remotes/origin/main"):
        git("fetch", "origin", "main:main")  # fast-forward only; fails quietly if main diverged

    code = 0
    if has_ref("refs/heads/local"):
        if has_ref("refs/heads/main"):
            code = copy_main(before)
        if code == 0 and out("symbolic-ref", "--short", "-q", "HEAD") != "local":
            moved = git("checkout", "local")
            if moved.returncode != 0:
                say(f"cannot switch to local: {moved.stderr.strip()}")
                code = 1
    code = restore() or code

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
