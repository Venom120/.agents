# Read-only disk scan for /disk-cleanup (Windows PowerShell 5.1+). Deletes nothing.
# Usage: scan.ps1 [-Root C:\] [-UserDir C:\Users\name]
param([string]$Root = "$env:SystemDrive\", [string]$UserDir = $env:USERPROFILE)
$ErrorActionPreference = 'SilentlyContinue'
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Collections.Generic;
public static class Scan {
  public static Dictionary<string,long> Dirs = new Dictionary<string,long>(StringComparer.OrdinalIgnoreCase);
  public static List<string> NodeModules = new List<string>(), Venvs = new List<string>();
  public static List<FileInfo> Big = new List<FileInfo>(), Db = new List<FileInfo>(), Vhdx = new List<FileInfo>();
  public static int Errors = 0, Links = 0;
  public static long Walk(DirectoryInfo d, bool inNm) {
    long total = 0;
    try {
      bool isNm = !inNm && d.Name == "node_modules";
      foreach (var e in d.EnumerateFileSystemInfos()) {
        try {
          var sub = e as DirectoryInfo;
          if (sub != null) {
            if ((sub.Attributes & FileAttributes.ReparsePoint) != 0) { Links++; continue; }
            total += Walk(sub, inNm || isNm);
          } else {
            var f = (FileInfo)e;
            if (((int)f.Attributes & (0x400000 | 0x1000)) != 0) continue; // cloud-only placeholder
            long n = f.Length; total += n;
            string x = f.Extension.ToLowerInvariant();
            if (f.Name == "pyvenv.cfg") Venvs.Add(d.FullName.TrimEnd('\\'));
            if (x == ".vhdx") Vhdx.Add(f);
            if (n > 20L<<20 && (x == ".db" || x == ".sql" || x == ".sqlite")) Db.Add(f);
            if (n > 200L<<20) Big.Add(f);
          }
        } catch { Errors++; }
      }
      if (isNm) NodeModules.Add(d.FullName);
    } catch { Errors++; }
    Dirs[d.FullName.TrimEnd('\\')] = total;
    return total;
  }
}
'@
function Format-Size($n) { '{0,8:N2} GB' -f ($n / 1GB) }
function Show-Title($t) { "`n== $t" }
function Show-Children($dir, $min) {
  Show-Title "$dir (items over $([math]::Round($min/1MB)) MB)"
  $p = $dir.TrimEnd('\')
  [Scan]::Dirs.GetEnumerator() | Where-Object { $_.Value -ge $min -and "$(Split-Path $_.Key -Parent)".TrimEnd('\') -eq $p } |
    Sort-Object Value -Descending | ForEach-Object { "$(Format-Size $_.Value)  $($_.Key)" }
}
function Show-Dirs($paths) {
  $paths | Sort-Object { [Scan]::Dirs[$_] } -Descending | ForEach-Object { "$(Format-Size ([Scan]::Dirs[$_]))  $_" }
}

$drive = New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($Root))
"FREE: $(Format-Size $drive.AvailableFreeSpace)  USED: $(Format-Size ($drive.TotalSize - $drive.TotalFreeSpace))"
$null = [Scan]::Walk([IO.DirectoryInfo]$Root, $false)
"Unreadable entries: $([Scan]::Errors)  Links not followed: $([Scan]::Links)"

$local = "$UserDir\AppData\Local"
Show-Children $Root 500MB
Show-Children $UserDir 200MB
Show-Children $local 200MB
Show-Children "$UserDir\AppData\Roaming" 200MB

Show-Title 'node_modules over 50 MB'
Show-Dirs ([Scan]::NodeModules | Where-Object { [Scan]::Dirs[$_] -ge 50MB })
$sum = ([Scan]::NodeModules | ForEach-Object { [Scan]::Dirs[$_] } | Measure-Object -Sum).Sum
"node_modules total: $(Format-Size $sum) in $([Scan]::NodeModules.Count) folders"
Show-Title 'venvs'
Show-Dirs ([Scan]::Venvs | Where-Object { $_ -notlike '*\uv\cache\*' })

foreach ($set in @(@('databases over 20 MB', [Scan]::Db), @('files over 200 MB', [Scan]::Big), @('vhdx', [Scan]::Vhdx))) {
  Show-Title $set[0]
  $set[1] | Sort-Object Length -Descending | ForEach-Object { "$(Format-Size $_.Length)  $($_.LastWriteTime.ToString('yyyy-MM-dd'))  $($_.FullName)" }
}

Show-Title 'caches and known folders'
foreach ($c in "$local\npm-cache", "$local\pip\cache", "$local\uv\cache", "$local\pnpm\store", "$local\pnpm-cache",
    "$UserDir\.cache", "$local\Temp", "$local\Ollama", "$UserDir\.ollama\models", "$UserDir\.claude\projects",
    "$($Root)Windows\Temp", "$($Root)Windows\SoftwareDistribution\Download", "$($Root)`$Recycle.Bin", "$($Root)Windows.old") {
  if ([Scan]::Dirs.ContainsKey($c)) { "$(Format-Size ([Scan]::Dirs[$c]))  $c" }
}
Show-Children "$UserDir\.cache" 50MB
Show-Children "$local\Temp" 100MB
$old = Get-ChildItem "$local\Temp" -Force | Where-Object { $_.Name -ne 'claude' } |
  ForEach-Object { if ($_.PSIsContainer) { Get-ChildItem $_.FullName -Recurse -Force -File } else { $_ } } |
  Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-1) } | Measure-Object Length -Sum
"Temp files older than 1 day (Claude's excluded): $(Format-Size $old.Sum)"

Show-Title 'Ollama update installers'
Get-ChildItem "$local\Ollama\updates*\*\OllamaSetup.exe" | ForEach-Object { "$(Format-Size $_.Length)  $($_.FullName)" }

Show-Title 'Ollama models'
$models = if ($env:OLLAMA_MODELS) { $env:OLLAMA_MODELS } else { "$UserDir\.ollama\models" }
Get-ChildItem "$models\manifests" -Recurse -File | ForEach-Object {
  $m = Get-Content $_.FullName -Raw | ConvertFrom-Json
  $n = ($m.layers | Measure-Object size -Sum).Sum + $m.config.size
  "$(Format-Size $n)  $($_.Directory.Name):$($_.Name)"
}

Show-Title 'duplicate editor extension versions'
Get-ChildItem $UserDir -Directory -Force | Where-Object { $_.Name -match '^\.(vscode|cursor|antigravity|windsurf)' } | ForEach-Object {
  Get-ChildItem "$($_.FullName)\extensions" -Directory |
    Group-Object { $_.Name -replace '-\d+\.\d+\.\d+.*$' } | Where-Object Count -gt 1 |
    ForEach-Object { Show-Dirs ($_.Group.FullName) }
  # .<guid> folders are half-finished or replaced installs
  Show-Dirs (Get-ChildItem "$($_.FullName)\extensions" -Directory -Force | Where-Object { $_.Name -match '^\.[0-9a-f]{8}-[0-9a-f-]{27}$' }).FullName
}

Show-Title 'Claude conversations (.jsonl plus same-named folder)'
$chats = Get-ChildItem "$UserDir\.claude\projects" -Recurse -File -Filter *.jsonl
foreach ($days in 0, 7, 14, 30) {
  $set = @($chats | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-$days) })
  $bytes = 0
  foreach ($f in $set) { $bytes += $f.Length + [long][Scan]::Dirs[($f.FullName -replace '\.jsonl$')] }
  "older than $days days: $($set.Count) files, $(Format-Size $bytes)"
}

Show-Title 'installed apps over 300 MB (check which look unused)'
$procs = (Get-Process).Path
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' |
  Where-Object { $_.DisplayName -and $_.EstimatedSize -gt 300KB } | Sort-Object EstimatedSize -Descending | ForEach-Object {
    $loc = "$($_.InstallLocation)".Trim('"').TrimEnd('\')
    $run = if (-not $loc) { 'unknown' } elseif (-not (Test-Path -LiteralPath $loc)) { 'FOLDER MISSING' } elseif ($procs -like "$loc\*") { 'running' } else { 'not running' }
    "$(Format-Size ($_.EstimatedSize * 1KB))  $($_.DisplayName)  [installed $($_.InstallDate), $run] $loc"
  }

Show-Title 'Docker'
if (Get-Command docker) { docker system df 2>&1 | Out-String } else { 'not installed' }
