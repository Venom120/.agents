---
description: "Free disk space on Windows, macOS or Linux: scan, report sizes, then clean only what the user approves."
argument-hint: "[report | caches | docker | conversations | all]"
---

Free space on the system drive. Arguments (empty = report): $ARGUMENTS

Detect the OS first; run the shared lines plus that OS's lines. Windows uses PowerShell, macOS and Linux use bash.

## Rules
- Scan first, read-only. Report each item with size, what it is and what deleting costs. Delete only what the user picks; an approval covers that run only.
- Record free space before and after every step.
- `.db` / `.sql` / `.sqlite` files: list them; ask before opening or deleting.
- `node_modules`, venvs, global npm and uv tools, models: flag them; the user approves each.
- Keep: `omniroute`, `ruflo`, Docker volumes, notes vaults, anything from the current session.
- Admin (`sudo`) steps and closing apps are the user's: give one command per `powershell` or `bash` block, then verify the result yourself.

## 1. Scan
- All: `node_modules`, folders with `pyvenv.cfg`, databases over 20 MB, files over 200 MB changed since the last cleanup; duplicate VS Code extension versions; Ollama models; apps that look unused (not running, no config).
- Windows: folder sizes under the user profile, `AppData\Local` and `AppData\Roaming`; `*.vhdx` files (Docker, Claude VM); `hiberfil.sys`; Ollama update installers.
- macOS: `df -h /`; `du -sh` under `~`, `~/Library/Caches`, `~/Library/Application Support`, `~/Library/Developer`; `Docker.raw` (`du -h`, it is sparse).
- Linux: `df -h /`; `du -xh --max-depth=1 ~ | sort -h`; `journalctl --disk-usage`; the package manager's cache.

## 2. Caches
- All: `npm cache clean --force`, `pip cache purge`, `uv cache clean`, `pnpm store prune` (check below first). Files held by running MCP servers stay locked: say so; `--force` only if approved.
- All: `~/.cache`; temp entries older than 1 day that you own, never Claude's temp folder; the older copy of each duplicated VS Code extension.
- Windows: `%TEMP%`; Ollama `updates_v2\*\OllamaSetup.exe`.
- macOS: `$TMPDIR`; `brew cleanup -n`, then `brew cleanup`; Xcode `DerivedData`; `xcrun simctl delete unavailable`.
- Linux: `/tmp`; `sudo apt-get clean`, `sudo dnf clean all` or `sudo pacman -Sc`; `sudo journalctl --vacuum-time=14d`.

### pnpm
- Windows, before the first `pnpm` call: read the launcher, `Get-Content (Get-Command pnpm).Source`. A target of `node_modules/pnpm/pnpm` without `.exe` means pnpm's install script was skipped, and running it opens an "Open with" dialog. Ask to repair, then run:
  1. `node "$env:APPDATA\npm\node_modules\pnpm\install.js"`
  2. `npm rebuild --global --ignore-scripts pnpm`
  3. Read the launcher again (target `pnpm.exe`), then `pnpm --version` prints a version.
- `pnpm store prune` stopping on an unreachable registered project (such as a stopped WSL distro): name the project and ask the user to make it reachable.

## 3. Docker
Engine running (ask the user to start it). `docker system df`, then `docker builder prune -a -f`. Images, containers and volumes only if named by the user.
- Linux (Docker Engine): the prune frees the space directly. Done.
- macOS: Docker Desktop shrinks `Docker.raw` itself; compare `du -h` before and after.
- Windows, in this order (skipping the trim wastes the compaction):
  1. `wsl -d docker-desktop -u root fstrim -v /mnt/docker-desktop-disk`
  2. User quits Docker Desktop from the tray, then in an admin PowerShell:
     - `wsl --shutdown`
     - `wsl -l -v` (docker-desktop must show Stopped)
     - ``Set-Content "$env:TEMP\compact.txt" "select vdisk file=`"$env:LOCALAPPDATA\Docker\wsl\disk\docker_data.vhdx`"`nattach vdisk readonly`ncompact vdisk`ndetach vdisk`nexit"``
     - `diskpart /s "$env:TEMP\compact.txt"`
  3. Compare the vhdx size before and after.

## 4. Claude conversations
- Count `~/.claude/projects/**/*.jsonl` by age (7, 14, 30 days) and ask for the cutoff; deletion is permanent.
- Delete each old `.jsonl` and its same-named folder.

## Leave or mention only
- Claude `vm_bundles`: the app rebuilds it on launch, so deleting it frees nothing lasting.
- Windows: hibernation file, offer `powercfg /hibernate off` (admin; also disables Fast Startup). Phone Link `CrossDevice`, cleared by unlinking the phone.
- macOS: local Time Machine snapshots (`tmutil listlocalsnapshots /`).

## Grade your own work
- [ ] Nothing deleted without approval in this run.
- [ ] Free space before and after is reported, from a real check.
- [ ] Locked, failed or skipped items are named.
- [ ] Keep list untouched.
- [ ] No command opened a dialog window.
