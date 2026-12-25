#!/usr/bin/env bash
# Read-only disk scan for /disk-cleanup (Linux and macOS, bash 3.2+). Deletes nothing.
# Usage: scan.sh [home-dir]
H="${1:-$HOME}"; H="${H%/}"
os="$(uname -s)"
shopt -s nullglob dotglob

title() { printf '\n== %s\n' "$1"; }
# stdin: "<KB><tab><path>" lines from du
gb() { sort -rn | awk -F'\t' '{printf "%8.2f GB  %s\n", $1/1048576, $2}'; }
# largest 25 of the given paths; with none, du would measure the current folder, so stop
sizes() { [ $# -gt 0 ] || return 0; du -skx "$@" 2>/dev/null | gb | head -n 25; }
dated() { while IFS=$'\t' read -r kb f; do printf '%s\t%s  %s\n' "$kb" "$(date -r "$f" +%F)" "$f"; done | gb; }

title 'free space'; df -h /
title "$H"; sizes "$H"/*
title "$H/.cache"; sizes "$H"/.cache/*

if [ "$os" = Darwin ]; then
  for d in Caches "Application Support" Developer; do title "$H/Library/$d"; sizes "$H/Library/$d"/*; done
  title 'temp'; sizes "${TMPDIR:-/tmp}"
  title 'Docker.raw (sparse: real size)'
  find "$H/Library/Containers/com.docker.docker" -name Docker.raw -exec du -k {} + 2>/dev/null | gb
  title 'local Time Machine snapshots'; tmutil listlocalsnapshots / 2>/dev/null
  title 'Homebrew cleanup (dry run)'; command -v brew >/dev/null && brew cleanup -n
  title '/Applications (check which look unused)'; sizes /Applications/*
else
  title '/tmp and package caches'; sizes /tmp /var/cache/apt/archives /var/cache/pacman/pkg /var/cache/dnf
  title 'journal'; command -v journalctl >/dev/null && journalctl --disk-usage 2>/dev/null
fi

title 'node_modules (top 25, then total)'
nm="$(find "$H" -xdev -type d -name node_modules -prune -exec du -sk {} + 2>/dev/null)"
printf '%s' "$nm" | gb | head -n 25
printf '%s\n' "$nm" | awk -F'\t' '$1 {s+=$1; n++} END {printf "total: %.2f GB in %d folders\n", s/1048576, n}'

title 'venvs'
find "$H" -xdev -type f -name pyvenv.cfg 2>/dev/null | while IFS= read -r f; do du -sk "${f%/*}"; done | gb

title 'databases over 20 MB'
find "$H" -xdev -type f \( -name '*.db' -o -name '*.sql' -o -name '*.sqlite' \) -size +20480k -exec du -k {} + 2>/dev/null | dated

title 'files over 200 MB'
find "$H" -xdev -type f -size +204800k -exec du -k {} + 2>/dev/null | dated

title 'Ollama models'
for models in "${OLLAMA_MODELS:-$H/.ollama/models}" /usr/share/ollama/.ollama/models; do
  find "$models/manifests" -type f 2>/dev/null | while IFS= read -r f; do
    name="${f%/*}"
    grep -oE '"size": *[0-9]+' "$f" | awk -F: -v n="${name##*/}:${f##*/}" '{s+=$2} END {printf "%8.2f GB  %s\n", s/1073741824, n}'
  done
done

title 'duplicate editor extension versions'
for dir in "$H"/.vscode*/extensions "$H"/.cursor*/extensions "$H"/.antigravity*/extensions "$H"/.windsurf*/extensions; do
  ls -1 "$dir" 2>/dev/null | sed -nE 's/-[0-9]+\.[0-9]+\.[0-9]+.*$//p' | sort | uniq -d |
    while IFS= read -r ext; do sizes "$dir/$ext"-[0-9]*; done
  sizes "$dir"/.????????-????-????-????-????????????   # half-finished or replaced installs
done

title 'Claude conversations (.jsonl plus same-named folder)'
for days in 0 7 14 30; do
  age=(); [ "$days" -gt 0 ] && age=(-mtime "+$days")
  find "$H/.claude/projects" -type f -name '*.jsonl' ${age[@]+"${age[@]}"} 2>/dev/null |
    while IFS= read -r f; do du -skc "$f" "${f%.jsonl}" 2>/dev/null | tail -n 1; done |
    awk -v d="$days" '{s+=$1; n++} END {printf "older than %s days: %d files, %.2f GB\n", d, n, s/1048576}'
done

title 'Docker'
if command -v docker >/dev/null; then docker system df 2>&1; else echo 'not installed'; fi
