#!/usr/bin/env python3
"""/setup: connect a clone to ~/.agents and link it into the installed harnesses.

Dry run by default; add --apply to change anything. Safe to run again: it asks
only about harnesses that are not linked yet, and never overwrites a real file.

If an older ~/.agents was renamed to ~/.agents.bak before cloning, the skills in it are
copied into library/imported on the private `local` branch (the backup is left as it is).

Steps: 1 make ~/.agents point at this clone (junction on Windows, symlink
elsewhere); 2 enable the git hooks and the private `local` branch (postpull.py);
3 link skills and commands into the chosen harnesses (sync.py); 4 give each
harness the global instructions (~/.agents/AGENTS.md); 5 link this repo's own
layer (.agents/commands, .agents/skills) into its harness folders.

Exit codes: 0 ok, 2 error, 3 harness choice needed (nothing changed).
"""
import argparse, importlib.util, json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sync  # noqa: E402

ROOT, HOME = sync.ROOT, sync.HOME
LAYER = ROOT / ".agents"
BOOTSTRAP = {"setup.md"}  # tracked real stubs the harness finds before any link exists


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def home_link(apply):
    target = HOME / ".agents"
    if target.exists() or target.is_symlink():
        same = target.resolve() == ROOT.resolve()
        return "OK ~/.agents is this clone" if same else f"STOP ~/.agents is another folder ({target.resolve()}); rename it to ~/.agents.bak, clone to ~/.agents, then rerun"
    return sync.link_directory(ROOT, target, "~/.agents", apply)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def exclude(paths, apply):
    """Keep our untracked links out of `git status` (this clone only)."""
    f = Path(git("rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
    have = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
    new = [p for p in paths if p not in have]
    if new and apply:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(have + new) + "\n", encoding="utf-8")


def import_backup(apply):
    """Copy the skills of a renamed ~/.agents into library/imported, committed on `local`."""
    old = HOME / ".agents.bak"
    found = sorted(old.glob("skills/*/SKILL.md")) + sorted(old.glob("library/*/*/SKILL.md"))
    added = []
    for skill in (f.parent for f in found):
        dst = ROOT / "library" / "imported" / skill.name
        if dst.exists() or skill.name in added:
            continue
        if apply:
            shutil.copytree(skill, dst, ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__"))
        added.append(skill.name)
    if apply and added and git("branch", "--show-current") == "local":
        who = [] if git("config", "user.email") else ["-c", "user.name=agents-setup", "-c", "user.email=agents-setup@localhost"]
        git("add", "--", "library/imported")
        git(*who, "commit", "-qm", "import skills from ~/.agents.bak")
    return [f"{'IMPORTED' if apply else 'PLAN import'} from ~/.agents.bak into library/imported (off until linked): {', '.join(added)}"] if added else []


def instructions(harness, apply, mcp):
    src = ROOT / "AGENTS.md"
    if harness == "claude":  # Claude reads CLAUDE.md, so import the shared file
        f = HOME / ".claude" / "CLAUDE.md"
        want = "@~/.agents/AGENTS.md\n"
        text = f.read_text(encoding="utf-8") if f.exists() else ""
        if "@~/.agents/AGENTS.md" in text:
            return "OK claude: ~/.claude/CLAUDE.md imports AGENTS.md"
        if text.strip() in ("", "@~/.agents/CLAUDE.md"):
            if apply:
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(want, encoding="utf-8")
            return f"{'WROTE' if apply else 'PLAN'} claude: {f} -> import AGENTS.md"
        return f"MANUAL claude: {f} has its own text; add the line {want.strip()}"
    if harness == "opencode":
        return f"{harness}: " + mcp.link(src, HOME / ".config" / "opencode" / "AGENTS.md", apply)
    return f"MANUAL {harness}: add ~/.agents/AGENTS.md to its global instructions (path not verified)"


def layer(harness, apply, mcp):
    out, made = [], []
    cmds = sorted((LAYER / "commands").glob("*.md"))
    skills = sorted(p for p in (LAYER / "skills").iterdir() if (p / "SKILL.md").exists()) if (LAYER / "skills").is_dir() else []
    if harness == "claude":
        for c in cmds:
            if c.name in BOOTSTRAP:
                continue
            dst = ROOT / ".claude" / "commands" / c.name
            out.append(f"claude command {c.name}: " + mcp.link(c, dst, apply))
            made.append(f".claude/commands/{c.name}")
        for s in skills:
            out.append(sync.link_directory(s, ROOT / ".claude" / "skills" / s.name, f"claude skill {s.name}", apply))
            made.append(f".claude/skills/{s.name}")
    elif harness == "opencode":
        out.append(sync.link_directory(LAYER / "commands", ROOT / ".opencode" / "commands", "opencode commands", apply))
        if skills:
            out.append(sync.link_directory(LAYER / "skills", ROOT / ".opencode" / "skills", "opencode skills", apply))
    else:
        out.append(f"MANUAL {harness}: link .agents/commands and .agents/skills into its project folder")
    exclude(made, apply)
    return out


def main():
    sys.stdout.reconfigure(line_buffering=True)  # keep our lines in order with the child scripts'
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--harness", help="comma-separated harness names to link (added to the saved ones)")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    mcp = load("mcp-link")

    detected = sync.discover()
    prior = sync.load_choices() or {}
    saved, declined = prior.get("harnesses", []), prior.get("declined", [])
    picked = [h.strip() for h in (a.harness or "").split(",") if h.strip()]
    new = [h for h in sorted(detected) if h not in saved and h not in picked and h not in declined]
    if new and a.harness is None:
        print("CHOICE_REQUIRED: harnesses")
        print("Not linked yet: " + ", ".join(f"{h}{'' if detected[h]['verified'] else ' (unverified)'}" for h in new))
        print("Already linked: " + (", ".join(saved) or "none"))
        print("Ask the user which of the not-linked ones to add (or 'none'), then run:")
        print("  python scripts/setup.py --harness <list> --apply")
        print(json.dumps({"choice_required": True, "new": new, "linked": saved}))
        return 3
    chosen = [h for h in dict.fromkeys(saved + picked) if h in detected or h in saved]

    msg = home_link(a.apply)
    print(msg)
    if msg.startswith("STOP"):
        return 2
    if a.apply:
        subprocess.run([sys.executable, str(HERE / "postpull.py"), "--install", "--no-sync"], cwd=ROOT, check=True)
    for line in import_backup(a.apply):
        print(line)
    cmd = [sys.executable, str(HERE / "sync.py"), "--harness", ",".join(chosen) or "none"] + (["--apply"] if a.apply else [])
    res = subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True, text=True)
    lines = [l for l in res.stdout.splitlines() if l.startswith(("LINK", "PLAN", "SKIP", "MANUAL", "ERROR", "Saved", "Refreshed"))]
    print(f"sync: {len(res.stdout.splitlines())} lines, {len(lines)} notable")
    print("\n".join(lines))
    if a.apply and a.harness is not None:  # remember the ones the user passed on, so we ask only about new ones
        data = sync.load_choices() or {}
        data["declined"] = sorted(set(declined) | {h for h in detected if h not in chosen})
        sync.choices_path().write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    for h in chosen:
        print(instructions(h, a.apply, mcp))
        for line in layer(h, a.apply, mcp):
            print(line)
    print(f"branch: {git('branch', '--show-current')}" + ("" if a.apply else "  (dry run: nothing changed)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
