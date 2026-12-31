#!/usr/bin/env python3
"""Synchronize this checkout's skills, commands, and Claude mods.

Harness choices are asked once and remembered per clone (in the Git directory,
never committed). Run by hand, by an AI agent (``--harness a,b --apply``) or by
the post-pull hook (``--apply`` reuses the saved choices). Existing real files
are never overwritten.

Exit codes: 0 ok, 2 error, 3 harness choice still needed (nothing was linked).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()
REPARSE_POINT = 0x400
NEED_CHOICE = 3

# name -> (home dir, skills dir or None for "reads ~/.agents directly", mode, verified)
# mode: native = reads the shared folder, folder = one link to the whole folder,
# per-skill = one link per skill. Unverified entries are standard guesses.
KNOWN = {
    "claude": (HOME / ".claude", HOME / ".claude" / "skills", "per-skill", True),
    "opencode": (HOME / ".config" / "opencode", HOME / ".config" / "opencode" / "skills", "per-skill", True),
    "codex": (HOME / ".codex", None, "native", True),
    "antigravity": (HOME / ".gemini", HOME / ".gemini" / "config" / "skills", "folder", True),
    "hermes": (HOME / ".hermes", HOME / ".hermes" / "skills", "per-skill", False),
    "copilot": (HOME / ".copilot", HOME / ".copilot" / "skills", "per-skill", False),
    "cursor": (HOME / ".cursor", HOME / ".cursor" / "skills", "per-skill", False),
    "kiro": (HOME / ".kiro", HOME / ".kiro" / "skills", "per-skill", False),
}
# Folders that hold a `skills` directory but are not a harness to link into.
NOT_HARNESS = {".agents", ".git", ".github", ".cache", ".npm", ".cargo", ".rustup", ".vscode"}


def is_link(path: Path) -> bool:
    is_junction = getattr(path, "is_junction", lambda: False)
    try:
        attributes = getattr(os.lstat(path), "st_file_attributes", 0)
    except OSError:
        attributes = 0
    return path.is_symlink() or is_junction() or bool(attributes & REPARSE_POINT)


def discover() -> dict[str, dict]:
    """Detected harnesses: the known table plus any ~/.<x>/skills or ~/.config/<x>/skills."""
    found: dict[str, dict] = {}
    homes: set[str] = set()
    for name, (home, skills, mode, verified) in KNOWN.items():
        try:
            if home.exists():
                found[name] = {"path": str(skills or ROOT / "skills"), "mode": mode, "verified": verified}
                homes.add(str(home))
        except OSError:
            pass
    for base in (HOME, HOME / ".config"):
        try:
            entries = sorted(base.iterdir())
        except OSError:
            continue
        for entry in entries:
            name = entry.name.lstrip(".")
            if str(entry) in homes or entry.name in NOT_HARNESS or name in found or not name:
                continue
            if base == HOME and not entry.name.startswith("."):
                continue
            try:
                if (entry / "skills").is_dir():
                    found[name] = {"path": str(entry / "skills"), "mode": "per-skill", "verified": False}
            except OSError:
                continue
    return found


def choices_path() -> Path:
    try:
        git_dir = subprocess.run(
            ["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
        return Path(git_dir) / "agents-sync.json"
    except (OSError, subprocess.CalledProcessError):
        return ROOT / ".agents-sync.json"


def load_choices() -> dict | None:
    try:
        return json.loads(choices_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save_choices(harnesses: list[str], exclude: list[str]) -> None:
    data = {"version": 1, "harnesses": harnesses, "exclude": exclude, "saved": time.strftime("%Y-%m-%dT%H:%M:%S")}
    choices_path().write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def ask_block(found: dict[str, dict]) -> str:
    names = ", ".join(sorted(found)) or "none detected"
    return "\n".join([
        "CHOICE_REQUIRED: harnesses",
        f"Detected: {names}",
        "Ask the user which of these to link (also 'all' or 'none'), then run:",
        "  python scripts/sync.py --harness <comma-separated-list> --apply",
        "The answer is saved for this clone, so this is asked only once.",
        json.dumps({"choice_required": True, "detected": found}),
    ])


def prompt_choice(found: dict[str, dict]) -> list[str] | None:
    """Ask on a terminal. Empty input asks again next time instead of saving."""
    names = sorted(found)
    print("Which harnesses should get links? (asked once, remembered for this clone)")
    for number, name in enumerate(names, 1):
        note = "" if found[name]["verified"] else "  (path not verified)"
        print(f"  {number}. {name}  {found[name]['path']}{note}")
    answer = input("Names or numbers, comma-separated, or 'all' / 'none': ").strip().lower()
    if not answer:
        return None
    if answer == "all":
        return names
    if answer == "none":
        return []
    picked = []
    for part in (p.strip() for p in answer.split(",") if p.strip()):
        picked.append(names[int(part) - 1] if part.isdigit() and 0 < int(part) <= len(names) else part)
    return picked


def make_link(source: Path, target: Path) -> None:
    if os.name != "nt":
        target.symlink_to(source, target_is_directory=True)
        return
    try:
        import _winapi
        _winapi.CreateJunction(str(source), str(target))
    except (ImportError, AttributeError, OSError):
        target_arg = str(target).replace("'", "''")
        source_arg = str(source).replace("'", "''")
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"New-Item -ItemType Junction -Path '{target_arg}' -Target '{source_arg}' | Out-Null"],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )


def link_directory(source: Path, target: Path, label: str, apply: bool) -> str:
    if not source.is_dir():
        return f"SKIP {label}: source missing ({source})"
    try:
        if target.parent.exists() and target.parent.resolve() == (ROOT / "skills").resolve():
            return f"OK {label}: target folder is the shared source itself"
    except OSError:
        pass
    if target.exists() or target.is_symlink():
        if is_link(target):
            try:
                if target.resolve() == source.resolve():
                    return f"OK {label}: already linked"
            except OSError:
                pass
            if not apply:
                return f"PLAN {label}: retarget {target} -> {source}"
            if os.name == "nt":
                subprocess.run(["cmd", "/c", "rmdir", str(target)], check=True, stdout=subprocess.DEVNULL)
            else:
                target.unlink()
        else:
            return f"SKIP {label}: target exists and is not this link ({target})"
    if not apply:
        return f"PLAN {label}: {target} -> {source}"
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        make_link(source, target)
    except (OSError, subprocess.CalledProcessError) as exc:
        return f"MANUAL {label}: create link {target} -> {source} ({exc})"
    return f"LINK {label}: {target} -> {source}"


COMMAND_STUB = "<!-- generated by scripts/sync.py; re-run sync to refresh -->"


def command_sources() -> list[Path]:
    """Command files: the shared set plus this repository's own .agents layer."""
    shared = ROOT / "commands"
    found = sorted(shared.glob("*.md")) if shared.is_dir() else []
    layer = ROOT / ".agents" / "commands"
    if layer.is_dir():
        found += sorted(layer.glob("*.md"))
    return found


def command_skill_stubs(exclude: set[str], apply: bool) -> list[str]:
    """Antigravity has no commands folder: it runs a command only as a skill.

    Each command file becomes a small pointer skill in the CLI's own global
    skills folder, so the command file stays the single source of truth.
    """
    out: list[str] = []
    base = HOME / ".gemini" / "antigravity-cli" / "skills"
    for src in command_sources():
        name = src.stem
        if name in exclude:
            continue
        try:
            text = src.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            out.append(f"SKIP antigravity command {name}: {exc}")
            continue
        match = re.search(r"^description:\s*(.+?)\s*$", text, re.MULTILINE)
        raw = match.group(1).strip().strip("\"'") if match else f"Run the {name} command"
        body = "\n".join([
            "---",
            f"name: {name}",
            f"description: {json.dumps(raw)}",
            "---",
            "",
            COMMAND_STUB,
            "",
            f"The user invoked this command. Read `{src}` and follow it exactly; the arguments typed after the command are in this message.",
            "",
        ])
        target = base / name / "SKILL.md"
        if target.exists():
            try:
                current = target.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                out.append(f"SKIP antigravity command {name}: {exc}")
                continue
            if COMMAND_STUB not in current:
                out.append(f"SKIP antigravity command {name}: {target} exists and was not made by sync")
                continue
            if current == body:
                out.append(f"OK antigravity command {name}: {target}")
            elif apply:
                target.write_text(body, encoding="utf-8")
                out.append(f"REFRESH antigravity command {name}: {target}")
            else:
                out.append(f"PLAN antigravity command {name}: refresh {target}")
            continue
        if not apply:
            out.append(f"PLAN antigravity command {name}: {target} -> {src}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
        out.append(f"LINK antigravity command {name}: {target} -> {src}")
    return out


def source_skills() -> list[Path]:
    base = ROOT / "skills"
    return sorted(p for p in base.iterdir() if p.is_dir() and (p / "SKILL.md").exists()) if base.exists() else []


def nested_skill_sources() -> list[tuple[str, Path]]:
    """Find SKILL.md files nested inside repository or Git submodule wrappers."""
    base = ROOT / "skills"
    found: list[tuple[str, Path]] = []
    if not base.exists():
        return found
    for wrapper in sorted(p for p in base.iterdir() if p.is_dir() and not is_link(p)):
        if (wrapper / "SKILL.md").exists():
            continue
        for skill_file in wrapper.rglob("SKILL.md"):
            if any(part in {".git", "node_modules", "__pycache__"} for part in skill_file.parts):
                continue
            try:
                text = skill_file.read_text(encoding="utf-8", errors="replace")[:2000]
            except OSError:
                continue
            match = re.search(r"^name:\s*([^\s]+)", text, re.MULTILINE)
            name = match.group(1).strip("'\"") if match else skill_file.parent.name
            found.append((name, skill_file.parent))
    return found


def materialize_nested_skills() -> list[str]:
    """Copy nested repository skills into real canonical .agents/skills dirs."""
    out: list[str] = []
    base = ROOT / "skills"
    for name, source in nested_skill_sources():
        target = base / name
        # Windows paths are case-insensitive: the Agent-Reach submodule wrapper
        # collides with the desired `agent-reach` skill directory.
        if target.exists() and not (target / "SKILL.md").exists():
            target = base / f"{name}-skill"
        if target.exists() or target.is_symlink():
            if is_link(target):
                out.append(f"ERROR {name}: canonical target is a link ({target})")
            else:
                out.append(f"OK {name}: canonical directory already exists")
            continue
        shutil.copytree(source, target)
        out.append(f"COPY {name}: {source} -> {target}")
    return out


def source_mods() -> list[Path]:
    base = ROOT / "mods"
    return sorted(p for p in base.iterdir() if p.is_dir()) if base.exists() else []


def canonical_link_issues() -> list[Path]:
    issues: list[Path] = []
    for base in (ROOT / "skills", ROOT / "mods"):
        if not base.exists():
            continue
        issues.extend(p for p in base.iterdir() if p.is_dir() and is_link(p))
    return sorted(issues)


def sync_harness(name: str, found: dict[str, dict], exclude: set[str], apply: bool) -> list[str]:
    shared_skills = ROOT / "skills"
    shared_commands = ROOT / "commands"
    info = found[name]
    out: list[str] = []
    if info["mode"] == "native":
        out.append(f"OK {name}: reads {shared_skills} directly")
    elif info["mode"] == "folder":
        out.append(link_directory(shared_skills, Path(info["path"]), f"{name} skills", apply))
    else:
        skill_target = Path(info["path"])
        for skill in source_skills():
            if skill.name in exclude:
                continue
            out.append(link_directory(skill, skill_target / skill.name, f"{name} skill {skill.name}", apply))
        if name in {"claude", "opencode"}:
            out.append(link_directory(shared_commands, skill_target.parent / "commands", f"{name} commands", apply))
    if name == "claude":
        mod_target = HOME / ".claude" / "mods"
        for mod in source_mods():
            out.append(link_directory(mod, mod_target / mod.name, f"Claude mod {mod.name}", apply))
    if name == "antigravity":
        out.extend(command_skill_stubs(exclude, apply))
    return out


def refresh_inventory() -> None:
    inventory = ROOT / "scripts" / "inventory.py"
    subprocess.run([sys.executable, str(inventory)], cwd=ROOT, check=False)


def library_skills() -> list[Path]:
    """Off by default: the only copy of each; projects link to it, sync.py never links it globally."""
    return sorted(p.parent for p in (ROOT / "library").glob("*/*/SKILL.md"))


def refresh_index() -> None:
    skills = source_skills()
    mods = source_mods()
    lines = [
        "# Orchestration index",
        "",
        "This checklist is generated by `python scripts/sync.py --apply`. Run it after",
        "adding a skill, command, or mod so the laptop agent can see the current set.",
        "",
        "## Sync checklist",
        "",
        "- [ ] Discover installed AI harnesses.",
        "- [ ] Ask the user which detected harnesses to configure.",
        "- [ ] Link every source skill to the selected harnesses.",
        "- [ ] Link shared commands where the harness supports them.",
        "- [ ] Link every tracked Claude mod, preserving its plugin manifest and hooks.",
        "- [ ] Run `scripts/inventory.py` and inspect broken links or duplicates.",
        "- [ ] Restart the selected desktop agents.",
        "",
        f"## Skills ({len(skills)})",
        "",
    ]
    lines.extend(f"- [ ] `{skill.name}` — `{skill.relative_to(ROOT)}`" for skill in skills)
    library = library_skills()
    lines.extend(["", f"## Library ({len(library)}, off globally, linked per project)", ""])
    lines.extend(f"- `{skill.name}` — `{skill.relative_to(ROOT).as_posix()}`" for skill in library)
    lines.extend(["", f"## Claude mods ({len(mods)})", ""])
    lines.extend(f"- [ ] `{mod.name}` — `{mod.relative_to(ROOT)}`" for mod in mods)
    if not mods:
        lines.append("- [ ] No tracked Claude mods. Add a complete mod under `mods/<name>` to distribute it.")
    lines.extend(["", "## Source directories", "", "- Skills: `skills/<name>/SKILL.md`", "- Library: `library/<group>/<name>/SKILL.md`", "- Commands: `commands/`", "- Mods: `mods/<name>/.claude-plugin/plugin.json` plus hook files when needed", ""])
    (ROOT / "INDEX.md").write_text("\n".join(lines), encoding="utf-8")


def split(value: str | None) -> list[str]:
    return [part.strip().lower() for part in (value or "").split(",") if part.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--harness", help="comma-separated harness names, 'all' or 'none'; saved on --apply")
    parser.add_argument("--exclude", help="comma-separated skill names never linked on this machine; saved on --apply")
    parser.add_argument("--apply", action="store_true", help="create links and refresh inventory/index")
    parser.add_argument("--refresh-index", action="store_true", help="refresh INDEX.md without changing links")
    parser.add_argument("--reset-choices", action="store_true", help="forget the saved harness choices")
    args = parser.parse_args()
    found = discover()
    saved = load_choices()
    print(json.dumps({"detected": found, "saved_choices": saved}, indent=2))
    if args.reset_choices:
        choices_path().unlink(missing_ok=True)
        print("Saved harness choices cleared.")
        return 0
    if args.refresh_index:
        for line in materialize_nested_skills():
            print(line)
        refresh_index()
        print("Refreshed INDEX.md.")
        return 0
    if args.apply:
        for line in materialize_nested_skills():
            print(line)
    issues = canonical_link_issues()
    if issues:
        print("ERROR: canonical .agents sources must be real directories; links found:", file=sys.stderr)
        for issue in issues:
            print(f"- {issue}", file=sys.stderr)
        return 2

    selected = split(args.harness)
    if "all" in selected:
        selected = sorted(found)
    elif "none" in selected:
        selected = []
    elif not args.harness and saved is not None:
        selected = list(saved.get("harnesses", []))
        gone = [h for h in selected if h not in found]
        if gone:
            print(f"WARN saved harness not detected on this machine, skipped: {', '.join(gone)}")
            selected = [h for h in selected if h in found]
    elif not args.harness:
        if args.apply and sys.stdin.isatty() and sys.stdout.isatty():
            picked = prompt_choice(found)
            if picked is None:
                print(ask_block(found))
                return NEED_CHOICE
            selected = picked
        else:
            print(ask_block(found))
            return NEED_CHOICE if args.apply else 0
    invalid = sorted(set(selected) - set(found))
    if invalid:
        print(f"ERROR unknown or undetected harness: {', '.join(invalid)}. Detected: {', '.join(sorted(found))}", file=sys.stderr)
        return 2
    exclude = split(args.exclude) if args.exclude is not None else list((saved or {}).get("exclude", []))
    if args.apply and (args.harness is not None or saved is None or args.exclude is not None):
        save_choices(selected, exclude)
        print(f"Saved choices to {choices_path()}")
    for harness in selected:
        print(f"## {harness}")
        for line in sync_harness(harness, found, set(exclude), args.apply):
            print(line)
    if args.apply:
        refresh_inventory()
        refresh_index()
        print("Refreshed manifests and INDEX.md. Restart configured desktop agents.")
    else:
        print("Dry run only. Add --apply to create the links.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
