# Platform inspection and safe targets

Commands are examples for an agent that is diagnosing a machine. Measure first;
never run a destructive command during inspection.

## macOS

Inspect:

```bash
df -h / /System/Volumes/Data
du -sh ~/* 2>/dev/null | sort -rh | head -20
du -sh ~/.[a-zA-Z]* 2>/dev/null | sort -rh | head -30
du -sh ~/Library/* 2>/dev/null | sort -rh | head -20
du -sh ~/Library/Application\ Support/* 2>/dev/null | sort -rh | head -20
du -sh ~/Library/Caches ~/Library/Containers ~/Library/Group\ Containers 2>/dev/null
tmutil listlocalsnapshots /
diskutil info / | grep -i purgeable
```

Safe caches (default targets):

- `~/.yarn/berry/cache` (and `~/.yarn/berry/metadata`) — Yarn package cache
- `~/.npm/_cacache`, `~/.npm/_npx` — npm cache and npx store
- `~/Library/Caches/Homebrew` — Homebrew downloads (`brew cleanup` also works)
- `~/.cache/uv`, `~/.cache/pip`, `~/Library/Caches/pip` — Python caches
- `~/Library/Application Support/Google/GoogleUpdater/crx_cache` — Chrome updater cache
- `~/Library/Caches/*` — per-app caches (check sizes first)
- `~/.cache/qmd/models`, `~/.lmstudio/extensions/backends` — redownloadable models/backends
- `~/Library/Developer/Xcode/DerivedData`, `~/Library/Developer/Xcode/iOS DeviceSupport` — Xcode caches
- `~/.gradle/caches`, `~/.cargo/registry/cache`, `~/go/pkg/mod/cache/download` — build caches
- Electron caches: `~/Library/Application Support/<App>/Cache` and `Code Cache`

Opt-in / destructive:

- Old app versions, e.g. `~/Library/Application Support/discord/app-*` (keep newest)
- `~/.codex/sessions`, `~/.codex/archived_sessions` older than N days
- Stale editor worktrees, e.g. `~/.cursor/worktrees/<project>/<id>` (age-based)
- `node_modules` of local tools (`~/.hermes/.../node_modules`) — reinstall to restore
- `docker system prune -af` (unused images, stopped containers, networks, build cache)
- SQLite history stores such as `~/.local/share/opencode/opencode.db` — prune old
  sessions by age, then `VACUUM` (see `script-contract.md`)
- APFS local snapshots via `tmutil deletelocalsnapshots <date>` — opt-in

Never touch without explicit instruction: Photos Library (`~/Pictures`,
`~/Library/Photos`), Mail (`~/Library/Mail`, `~/Library/Containers/com.apple.mail`),
Messages, Keychains, Safari/Chrome/Firefox profiles, `~/Library/Group Containers`,
`~/Library/Metadata` (Spotlight), `~/Library/Mobile Documents` (iCloud), `.ssh`,
`.gnupg`, `/System`, and `/Library` caches that need `sudo`.

Cautions:

- `du` double-counts hardlinks and can show APFS purgeable space differently
  from `df`; confirm with a real cleanup.
- Do not run a sudo system-cache purge as a first step; target user-space caches.
- VM disk images (Colima/Lima/Docker) often do not shrink after deleting files
  inside them; `colima prune` only prunes cached assets, not the VM disk.

## Linux

Inspect:

```bash
df -h
du -xhd1 / 2>/dev/null | sort -rh | head -20
du -sh ~/* ~/.[a-zA-Z]* 2>/dev/null | sort -rh | head -30
journalctl --disk-usage
```

Safe caches (default targets):

- `~/.cache/*` per-app caches (pip, uv, yarn, qmd models, thumbnails)
- `~/.npm/_cacache`, `~/.yarn/berry/cache`, `~/.local/share/pnpm/store`
- `~/.cargo/registry/cache`, `~/.gradle/caches`, `~/go/pkg/mod/cache/download`
- Package-manager caches: `apt-get clean` / `apt-get autoclean`,
  `dnf clean all`, `pacman -Sc` (prompt), `flatpak uninstall --unused`
- `journalctl --vacuum-time=14d` (may need sudo), `/var/cache/apt/archives`
  (may need sudo), `/tmp`, `/var/tmp` aged files

Opt-in / destructive:

- Old session/history stores and stale editor worktrees (age-based)
- `docker system prune -af`
- Old kernel packages, unused snap revisions (verify first)

Never touch: `/usr`, `/etc`, `/boot`, user dotfiles/config, `.ssh`, `.gnupg`,
personal media/documents.

## Windows (PowerShell)

Inspect:

```powershell
Get-PSDrive -PSProvider FileSystem
Get-ChildItem $HOME -Directory -Force | ForEach-Object {
  $bytes = (Get-ChildItem $_.FullName -Recurse -Force -ErrorAction SilentlyContinue |
            Measure-Object -Property Length -Sum).Sum
  [pscustomobject]@{ Name = $_.Name; GB = [math]::Round($bytes / 1GB, 2) }
} | Sort-Object GB -Descending | Select-Object -First 20
```

Safe caches (default targets):

- `$env:LOCALAPPDATA\Temp`, `$env:TEMP` — aged temp files
- `$env:LOCALAPPDATA\pip\Cache`, `$env:LOCALAPPDATA\npm-cache`,
  `$env:APPDATA\npm-cache`, `$env:USERPROFILE\.yarn\berry\cache`
- `$env:LOCALAPPDATA\Google\GoogleUpdater\crx_cache`
- `$env:LOCALAPPDATA\Discord\app-*` — keep the newest version only
- `$env:USERPROFILE\.cache\qmd\models`, editor/Electron caches
- Optional/elevated: Storage Sense, Disk Cleanup (`cleanmgr`),
  `DISM /Online /Cleanup-Image /StartComponentCleanup`

Opt-in / destructive:

- Docker/WSL2 virtual disks (`ext4.vhdx`): run `docker system prune -af`, then
  compact the VHDX with `Optimize-VHD`/diskpart (WSL must be shut down)
- Windows Update download cache (`C:\Windows\SoftwareDistribution\Download`) —
  stop `wuauserv` first; elevated
- Old session/history stores and stale worktrees (age-based)

Never touch: `C:\Windows` and WinSxS directly, `Program Files`, user Documents,
Photos, `.ssh`, credential stores.

## One-click launchers

Generate these next to the script only when helpful; they call the same
interactive CLI so the confirmation flow stays intact.

macOS (`Clean Storage.command`, `chmod +x`):

```bash
#!/usr/bin/env bash
exec "$HOME/Developer/others/clean-storage"
```

Double-clicking opens Terminal and runs it interactively.

Windows (`clean-storage.cmd`):

```bat
@echo off
py -3 "%USERPROFILE%\tools\clean-storage.py" %*
pause
```

Linux (`clean-storage.desktop`):

```ini
[Desktop Entry]
Type=Application
Name=Clean Storage
Terminal=true
Exec=sh -c "exec \"$HOME/Developer/others/clean-storage\""
```
