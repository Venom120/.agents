#!/usr/bin/env bash
# Idempotent: make <target-dir>/<skill> a link to ~/.agents/skills/<skill>,
# or to ~/.agents/library/<group>/<skill> (off globally: pass a project's .claude/skills).
#   Windows (Git Bash/MSYS): directory junction via mklink /J (no admin rights needed)
#   macOS / Linux:           symbolic link via ln -s
# Usage: link-skill.sh <skill-name> [target-skills-dir] [source-dir]   (default target: ~/.claude/skills)
#   source-dir: link to this skill folder instead of ~/.agents (a project's .agents/skills/<skill> -> its .claude/skills)
# Rollback: Windows: cmd //c "rmdir $(cygpath -w <link>)"   |   macOS/Linux: rm <link>   (never touches the source)
set -euo pipefail
skill="$1"; target="${2:-$HOME/.claude/skills}"; given="${3:-}"
src="${given:-$HOME/.agents/skills/$skill}"
if [ -z "$given" ] && [ ! -d "$src" ]; then
  for d in "$HOME"/.agents/library/*/"$skill"; do [ -d "$d" ] && src="$d"; done
  case "$src" in
    */library/*) [ $# -ge 2 ] || { echo "$skill is off globally: give a project skills dir" >&2; exit 1; } ;;
  esac
fi
[ -d "$src" ] || { echo "MISSING source: $src" >&2; exit 1; }
mkdir -p "$target"
link="$target/$skill"
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    if [ -e "$link" ] || [ -L "$link" ]; then
      if cmd //c "dir /AL $(cygpath -w "$target")" 2>/dev/null | grep -q "<JUNCTION> *$skill "; then echo "ok (already linked) $skill"; exit 0; fi
      echo "SKIP $skill: $link exists and is not a junction" >&2; exit 2
    fi
    cmd //c "mklink /J $(cygpath -w "$link") $(cygpath -w "$src")" >/dev/null && echo "linked $skill" ;;
  *)
    if [ -L "$link" ]; then
      [ "$(readlink "$link")" = "$src" ] && { echo "ok (already linked) $skill"; exit 0; }
      echo "SKIP $skill: $link is a symlink to another target" >&2; exit 2
    fi
    [ -e "$link" ] && { echo "SKIP $skill: $link exists and is not a symlink" >&2; exit 2; }
    ln -s "$src" "$link" && echo "linked $skill" ;;
esac
