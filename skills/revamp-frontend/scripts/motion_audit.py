#!/usr/bin/env python3
"""Read-only heuristic audit for the mandatory motion rules in SKILL.md.

FIX   = the code appears to break a rule.
CHECK = the file has the element a rule is about and no visible sign of the fix.
"""
import argparse
import os
import re
import sys
from pathlib import Path

LIMIT = 200
EXTENSIONS = {".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte", ".astro", ".html", ".css", ".scss", ".less"}
SKIP_DIRS = {"node_modules", "dist", "build", "out", "coverage", "vendor", "target", "__tests__", "__pycache__"}
SKIP_FILE = re.compile(r"\.(min\.(js|css)|d\.ts|(test|spec|stories)\.[jt]sx?|config\.[cm]?[jt]s)$")

# (rule, pattern): a match is a violation.
FIX = [
    (1, r"scale\(\s*0(\.0+)?\s*\)|\bscale\s*:\s*0(?![.\d])|(?<![\w-])scale-0(?![\w.])"),
    (6, r"transition(-property)?\s*:[^;{}]*(?<![\w-])(top|left|right|bottom)(?![\w-])"
        r"|transition-\[[^\]]*(?<![\w-])(top|left|right|bottom)(?![\w-])"
        r"|(animate|whileHover|whileTap|exit)=\{\{[^}]*(?<![\w-])(top|left|right|bottom)\s*:"),
    (6, r"@keyframes[^{]*\{(?:[^{}]*\{[^{}]*\})*?[^{}]*\{[^{}]*(?<![\w-])(top|left|right|bottom)\s*:"),
]

# (rule, trigger, sign of the fix, message)
CHECK = [
    (3, r"type=[\"']password[\"']", r"shake", "password field without a shake on error"),
    (4, r"<Stepper\b|currentStep|activeStep|setStep\(", r"translateX|translate-x|\bx\s*:|slide|direction",
     "stepper without a directional slide"),
    (8, r"<Tooltip\b|role=[\"']tooltip[\"']", r"delayDuration|skipDelay|TooltipProvider|delayGroup|DelayGroup|warm",
     "tooltip without a shared delay group"),
    (9, r"onDragEnd|onPointerUp|onTouchEnd|[\"'](pointerup|touchend)[\"']", r"spring|velocity",
     "drag release without a velocity spring"),
    (10, r"carousel|swiper|drag=[\"']x|onPointerMove|onTouchMove", r"rubber|elastic|resistance",
     "drag or carousel without edge resistance"),
]


def source_files(root):
    for folder, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(names):
            if Path(name).suffix in EXTENSIONS and not SKIP_FILE.search(name):
                yield Path(folder, name)


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def audit(root, offset=0):
    """Return (findings, scanned, total). Findings are (kind, rule, path, line, message)."""
    root = Path(root)
    files = list(source_files(root))
    texts = {f: f.read_text(encoding="utf-8", errors="replace") for f in files}
    # Project-wide fixes usually live in one global file, so look for them everywhere.
    everything = "\n".join(texts.values())
    has_interpolate = re.search(r"interpolate-size\s*:\s*allow-keywords|calc-size\(", everything)
    has_press = re.search(r"active:(\[transform:)?scale|:active[^{]*\{[^}]*scale|whileTap=", everything)

    batch = files[offset:offset + LIMIT]
    findings = []
    for path in batch:
        text, name = texts[path], path.relative_to(root).as_posix()

        def add(kind, rule, match, message):
            findings.append((kind, rule, name, line_of(text, match.start()), message))

        for rule, pattern in FIX:
            for match in re.finditer(pattern, text):
                add("FIX", rule, match, match.group(0).strip().splitlines()[-1].strip()[:80])
        if not has_interpolate:
            for match in re.finditer(r"transition(-property)?\s*:[^;{}]*(?<![\w-])(max-)?height"
                                     r"|transition-\[(max-)?height", text):
                add("FIX", 5, match, "height transition and no interpolate-size in the project")
        if not has_press:
            match = re.search(r"<button\b|<Button\b", text)
            if match:
                add("FIX", 2, match, "button and no pressed scale anywhere in the project")
        theme = re.search(r"classList\.(toggle|add|remove)\(\s*[\"']dark[\"']|setAttribute\(\s*[\"']data-theme"
                          r"|dataset\.theme\s*=|<ThemeProvider\b[^>]*attribute=", text)
        if theme and not re.search(r"disableTransitionOnChange|transition\s*:\s*none|no-transition", text):
            add("FIX", 7, theme, "theme switch without turning transitions off")
        for rule, trigger, sign, message in CHECK:
            match = re.search(trigger, text, re.IGNORECASE if rule == 10 else 0)
            if match and not re.search(sign, text, re.IGNORECASE):
                add("CHECK", rule, match, message)
    return findings, len(batch), len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", help="project or source folder")
    parser.add_argument("--offset", type=int, default=0, help=f"skip this many files (batches of {LIMIT})")
    args = parser.parse_args()
    if not Path(args.root).is_dir() or args.offset < 0:
        parser.error("root must be a folder and --offset must not be negative")

    findings, scanned, total = audit(args.root, args.offset)
    for kind, rule, path, line, message in findings:
        print(f"{kind:5} rule {rule:<2} {path}:{line}  {message}")
    print(f"\n{len(findings)} findings in {scanned} of {total} files.")
    end = args.offset + scanned
    if end < total:
        print(f"{total - end} files not scanned. Next batch: --offset {end}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
