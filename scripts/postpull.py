#!/usr/bin/env python3
"""Copy what is new on `main` into the private `local` branch, then re-sync harness links.

Run by the tracked hooks in .githooks (a `git pull` on main) once installed:

    python scripts/postpull.py --install      # one time per clone: enable the hooks, run once
    python scripts/postpull.py                # from local: fetch origin/main and copy it

Steps: update `main` -> when it has something new, DISCARD uncommitted changes to tracked
files and copy it into `local` (merge if the two share history, else cherry-pick; `local`
is created from `main` on a fresh clone) -> init submodules -> scripts/sync.py --apply.
Ends on `local`. Untracked files are left alone. Nothing is ever pushed.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import relocate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GUARD = "AGENTS_POSTPULL"  # our own checkout and merge fire hooks again
MARK = "refs/agents/synced-main"  # last main commit cherry-picked into local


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
    """Switch to local, throwing away uncommitted changes to tracked files."""
    if changed():
        say(f"discarding uncommitted changes:\n{changed()}")
    for command in (("checkout", "-f", "local"), ("reset", "--hard", "-q")):
        done = git(*command)
        if done.returncode != 0:
            say(f"cannot switch to local: {done.stderr.strip()}")
            return False
    relocate.apply(reverse=True)  # original paths, so main applies cleanly; run() redoes them
    return True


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
    moved_paths = relocate.apply()  # also after a conflict, so local is never left un-relocated
    if moved_paths:
        say(f"pointed {len(moved_paths)} file(s) at ~/{relocate.folder()}")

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
