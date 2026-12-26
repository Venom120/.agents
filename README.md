# Agent tooling repository

This repository is the local source of truth for reusable agent skills, commands,
scripts, and harness adapters.

Start with [SETUP.md](SETUP.md) when installing this orchestration on a user's
laptop. It discovers installed harnesses, asks which supported harnesses to
configure, runs the sync pipeline, and refreshes [INDEX.md](INDEX.md).

## Local setup

Clone the repository (ideally at `~/.agents`), open it in a harness and run
`/setup`. It points `~/.agents` at the clone, enables the git hooks, creates the
private `local` branch, asks which installed harnesses to link (skills, commands
and the global instructions in [AGENTS.md](AGENTS.md)) and links this repo's own
layer from `.agents/`. Run it again later to add harnesses that are not linked
yet. `/setup` is a Claude Code command; in another harness, attach
[SETUP.md](SETUP.md) or run `python scripts/setup.py` (dry run) and
`python scripts/setup.py --harness <names> --apply`.

Rules for editing this repo itself are in [.agents/AGENTS.md](.agents/AGENTS.md).

### Enable Git hooks on each laptop

The repository hooks live in `.githooks`, but Git does not activate them
automatically. Hook configuration is local to each clone, so repeat this setup
after cloning on every laptop. From the repository root, run the one-time setup
command in [SETUP.md](SETUP.md). This enables the post-pull harness sync hooks,
blocks direct commits to public `main`, and blocks publishing the private
`local` branch:

PowerShell on Windows:

```powershell
python scripts/postpull.py --install
git config --show-origin --get core.hooksPath
```

Git for Windows supplies the shell needed by these hooks; no `chmod` command is
needed from PowerShell or Command Prompt. The setup command configures
`core.hooksPath` as `.githooks` and also performs the initial branch, submodule,
and harness-sync setup described in `SETUP.md`.

On macOS or Linux, use the same setup command with `python3`. The hook files are
tracked with their executable bit, so a normal Git clone does not need `chmod`.
If permissions were lost when copying the checkout or extracting an archive,
run this from the repository root before setup:

```sh
chmod +x .githooks/post-merge .githooks/post-rewrite .githooks/pre-commit .githooks/pre-push
python3 scripts/postpull.py --install
git config --show-origin --get core.hooksPath
```

To enable only the hooks in an existing clone without rerunning the full
one-time setup, run `git config --local core.hooksPath .githooks` from the
repository root. The verification command should print `.githooks`.

### Link a manually added skill on Windows

After adding a skill directory under `C:\Users\<username>\.agents\skills`,
replace `your-skill-name` below with that directory name. These commands create
a directory junction, so Claude reads the canonical skill files from `.agents`.

PowerShell:

```powershell
$skill = "your-skill-name"
$source = Join-Path $HOME ".agents\skills\$skill"
$target = Join-Path $HOME ".claude\skills\$skill"
New-Item -ItemType Directory -Force -Path (Split-Path $target) | Out-Null
New-Item -ItemType Junction -Path $target -Target $source
```

Command Prompt:

```cmd
set "SKILL=your-skill-name"
if not exist "%USERPROFILE%\.claude\skills" mkdir "%USERPROFILE%\.claude\skills"
mklink /J "%USERPROFILE%\.claude\skills\%SKILL%" "%USERPROFILE%\.agents\skills\%SKILL%"
```

The target link must not already exist. To remove only the link while keeping
the skill source, use `rmdir "%USERPROFILE%\.claude\skills\%SKILL%"` in
Command Prompt or `Remove-Item $target` in PowerShell.

## Desktop-agent plugins, skills, and Claude mods

Skills and Claude mods use different discovery paths. A skill is a directory
containing `SKILL.md`; a Claude mod is a plugin module containing a
`.claude-plugin\plugin.json` and, when applicable, a `hooks\hooks.json`.
Linking a skill does not activate a Claude mod's hooks.

### Install a plugin repository and expose all skills

Keep the external checkout under `.agents` and keep it ignored by the parent
repository. Copy its skills into the real canonical `.agents\skills` directory;
never create a junction or symlink inside `.agents\skills`. For example, the
Elephant-Goldfish Model checkout is:

```text
%USERPROFILE%\.agents\elephant-goldfish-model
```

On Windows, install each new skill as a real directory in the shared source,
then link that canonical directory to Claude:

```powershell
$repo = Join-Path $HOME ".agents\elephant-goldfish-model"
$shared = Join-Path $HOME ".agents\skills"
$claude = Join-Path $HOME ".claude\skills"
New-Item -ItemType Directory -Force -Path $shared, $claude | Out-Null
Get-ChildItem (Join-Path $repo "skills") -Directory | ForEach-Object {
    $source = Join-Path $shared $_.Name
    $target = Join-Path $claude $_.Name
    if (-not (Test-Path $source)) {
        Copy-Item -LiteralPath $_.FullName -Destination $source -Recurse
    }
    if (-not (Test-Path $target)) {
        New-Item -ItemType Junction -Path $target -Target $source | Out-Null
    }
}
```

Codex discovers the real shared `.agents\skills` directories directly. Claude Code
uses the `.claude\skills` junctions. Restart the desktop agent after adding or
updating skills. The sync pipeline rejects links in `.agents\skills` or
`.agents\mods` so the source remains portable and self-contained.

### Install and expose Claude mods

Keep each mod as a real canonical directory under `.agents\mods\<mod-name>`, then link
the complete mod directory into Claude's mod directory. Preserve the manifest
and hook files; do not link only the hook source:

```powershell
$modName = "cache-keeper"
$source = Join-Path $HOME ".agents\mods\$modName"
$target = Join-Path $HOME ".claude\mods\$modName"
New-Item -ItemType Directory -Force -Path (Split-Path $source), (Split-Path $target) | Out-Null
if (-not (Test-Path $target)) {
    New-Item -ItemType Junction -Path $target -Target $source
}
```

Apply the same procedure to every directory under `.agents\mods`; do not
assume that installing a plugin repository's skills also installs its mods.
After linking mods, restart Claude so its mod loader registers the plugin and
hooks. The current local Claude mod inventory includes `cache-keeper`, whose
manifest is `.claude-plugin\plugin.json` and whose hook registration is
`hooks\hooks.json`.

Generated inventory manifests are machine-local and intentionally ignored by
Git. Cleanup reports and other local backups are also not part of the public
repository.

## Branch workflow

- `local` is the private working branch used by local harnesses. It is not
  pushed to `origin` and intentionally has no upstream. Run
  `python scripts/postpull.py` from `local` to fetch the latest `main` and copy
  it into the private branch. This discards uncommitted changes to tracked files
  when there is something new.
- `main` is the sanitized public branch. Changes are copied to it explicitly,
  never merged from `local`, and only `main` is pushed.
- Keep the working tree on `local` when running harnesses that need local
  manifests or other ignored files.
- The pre-commit hook blocks direct commits on `main` while allowing CP
  cherry-picks. The pre-push hook rejects pushes from `local`; VS Code's Sync or
  Publish action cannot publish the private branch, though the UI action itself
  may remain visible.

The `cp` flow is: work and commit on `local` → copy the approved commit to
`main` with cherry-pick → push only `main` → switch back to `local` immediately.

The public branch must not contain credentials, personal contact information,
machine-specific paths, generated manifests, or local cleanup reports.

## Repository guidance

Contributor and agent workflow rules are documented in
[AGENTS.md](AGENTS.md). The repository's reusable skills are under
[skills/](skills/), and shared helper scripts are under [scripts/](scripts/).

## Library (off by default)

`library/<group>/<name>` holds skills that are not global: `security`, `games`, `llm-agents`, `design-media`, `youtube`.
It is the only copy: edit skills here, and link them into projects instead of copying them.
No harness reads it and `sync.py` never links it. Link one into a project when needed:

```bash
bash ~/.agents/scripts/link-skill.sh <name> <project>/.agents/skills
bash ~/.agents/scripts/link-skill.sh <name> <project>/.claude/skills <project>/.agents/skills/<name>
```

The first line links into the project's `.agents/skills`; the second links a harness folder (`.claude`, `.cursor`, `.opencode`, ...) to that project link.
`/init-playbook` decides per project what to switch on and asks which harness folders to link.
