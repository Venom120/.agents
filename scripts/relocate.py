#!/usr/bin/env python3
"""Point home-folder references at a clone that does not live at ~/.agents.

Does nothing unless this clone has `git config agents.relocate <folder>` (set by
setup.py when ~/.agents already belongs to someone else). Rewrites `~/.agents`,
`$HOME/.agents` and the Windows forms in skills and instructions, and commits
the result on the private `local` branch only. `reverse=True` puts the original
paths back, so postpull.py can take new `main` changes without conflicts.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCOPE = ["AGENTS.md", "skills", "commands", "reference", "library", "scripts/*.sh"]
PREFIX = rb"((?:~|\$HOME|\$\{HOME\}|%USERPROFILE%|\$env:USERPROFILE)[/\\])"


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True)
    return done.stdout


def folder() -> str:
    """The folder under the home directory set for this clone, or '' for a normal install."""
    done = subprocess.run(["git", "config", "agents.relocate"], cwd=ROOT, capture_output=True, text=True)
    return done.stdout.strip()


def rewrite(data: bytes, old: str, new: str) -> bytes:
    pattern = PREFIX + re.escape(old.encode()) + rb"(?![\w-])"
    return re.sub(pattern, lambda m: m.group(1) + new.encode(), data)


def apply(reverse: bool = False, name: str = "", write: bool = True) -> list[str]:
    """Rewrite and commit on `local`. Returns the files changed (or that would change)."""
    name = name or folder()
    if not name:
        return []
    if write and git("branch", "--show-current").strip() != "local":
        return []
    old, new = (name, ".agents") if reverse else (".agents", name)
    changed = []
    for rel in git("ls-files", "-z", "--", *SCOPE).split("\0"):
        path = ROOT / rel
        if not rel or not path.is_file() or path.is_symlink():
            continue
        data = path.read_bytes()
        result = rewrite(data, old, new)
        if result != data:
            changed.append(rel)
            if write:
                path.write_bytes(result)
    if changed and write:
        git("add", "--", *changed)
        # A fixed identity: a first-time user may not have told Git their name yet.
        git("-c", "user.name=agents-setup", "-c", "user.email=agents-setup@localhost",
            "commit", "-qm", f"relocate: {old} -> {new}")
    return changed
