---
name: disk-space-cleanup
description: Diagnose disk space pressure on macOS, Linux, or Windows and generate a guarded one-command cleanup script with a one-click launcher. Use when the disk is full, storage keeps running out, ENOSPC or "no space left on device" / "database or disk is full", low disk space, free up disk space, clean caches, storage cleanup, or when asked to build a reusable cleanup command for a machine.
compatibility: opencode
metadata:
  purpose: storage-diagnostics-and-cleanup-automation
  platforms: macos, linux, windows
---

# Disk Space Cleanup

Turn "my disk is full" into a measured diagnosis and a safe, reusable cleanup
command tailored to the machine.

## Outcome

A single command (for example `clean-storage`) that:

- scans a curated set of regenerable caches and history stores,
- shows an honest plan with exact sizes and disk health,
- asks for confirmation, then cleans with per-target progress,
- prints a summary with freed space and disk free before/after,
- supports `--dry-run`, has safe defaults, gates destructive targets behind
  explicit flags, and requires typed confirmation for irreversible removal.

Optionally a one-click launcher (macOS `.command`, Windows `.cmd`, Linux
`.desktop`).

## Rules

- The audit is read-only. Do not delete user data while investigating.
- Never "free space" by removing personal files, browser profiles, keys, Mail,
  Messages, Photos, Documents, or anything under a system directory.
- Prefer regenerable caches (package-manager caches, model/runtime downloads,
  updater caches, app caches) as default targets.
- Anything that removes history or user work is opt-in, age-limited, and
  confirmed explicitly.
- Verify the generated script against a throwaway fixture (temporary `HOME`,
  fake cache files, fake SQLite DB) before the user runs it for real.
- If the disk is critically full, avoid temp-space-heavy operations until
  caches are cleared first — notably SQLite `VACUUM`, which needs free space.

## Workflow

### 1. Detect the environment

- Identify OS, shell, home directory, and the filesystem holding the home dir.
- Check free space and total capacity.

### 2. Find the real consumers

Measure instead of guessing. Per-OS commands and known offenders live in
`references/platforms.md`.

- Top-level home directories (`du -sh ~/* ~/.[a-zA-Z]*`) and `~/Library` on macOS.
- Application-data hogs: SQLite DBs, append-only event/audit logs, session
  history, model caches, runtime downloads, Electron caches, updater installers,
  Docker/Colima/WSL VM disks.
- Package-manager caches (yarn, npm, pnpm, pip/uv, cargo, go, gradle).
- Stale generations (old app versions, old worktrees, archived sessions).
- Note which targets regrow quickly (history/log DBs) versus fixed downloads.

### 3. Classify every candidate

Use three buckets and include each in the report:

| Bucket | Meaning | Examples |
| --- | --- | --- |
| Safe cache (default) | Regenerated on demand; no user data | yarn/npm/pnpm cache, updater crx cache, model/runtime downloads, app caches |
| Opt-in / destructive | Regenerable or age-prunable but can lose history or work | old session history, agent/codex logs, stale editor worktrees, `node_modules`, `docker system prune` |
| Never touch | User data, credentials, system state | Photos, Documents, Downloads you did not verify, `.ssh`/`.gnupg`, keychains, browser profiles, Mail, Messages, system directories |

Measure each safe/opt-in candidate's size. For history stores, count
sessions/rows within the retention window rather than guessing bytes.

### 4. Generate the single command

Follow `references/script-contract.md` for the CLI contract, states, flags,
safety guards, and tests.

- Write a standalone script (Python 3 stdlib is a good default).
- Put it in a user-owned tools directory (ask, or use a sensible default such
  as `~/Developer/others` or `~/bin`), make it executable, and symlink it into
  a PATH directory so it is a single word.
- Build every path from the home directory at runtime; never hardcode another
  machine's layout.
- Default to the safe cache set. Gate destructive targets behind flags
  (for example `--opencode-days 30`, `--all`).
- Add an optional one-click launcher for the OS.

### 5. Verify before handing over

- Run `--dry-run` on the real machine and show the plan.
- Run the full clean path against a throwaway fixture and assert: old history
  removed, recent kept, cascades correct, DB compacted, targets emptied, and
  the gate/error/empty exit codes behave.
- Test interactive confirmations (pseudo-terminal) and the non-TTY gate.
- Do not clean the real machine unless the user approves.

### 6. Report

- Findings: biggest consumers with sizes, what regrows, safe vs opt-in.
- The generated command path and how to run it (`--dry-run` first).
- What was excluded and why.
- Verification evidence and remaining risks.

## References

- `references/platforms.md` — per-OS inspection commands, safe targets, and
  never-touch areas.
- `references/script-contract.md` — CLI states, flags, safety guards, SQLite
  compaction, launchers, and the verification checklist.

## Anti-patterns

- `rm -rf` on broad paths, or following symlinks while deleting.
- Requiring `sudo` or touching system caches as a first step.
- Deleting an app's database outright instead of pruning old records and
  compacting.
- Fake progress percentages, silent destructive deletes, or "undo" promises for
  irreversible removal.
- Reporting a "total reclaimable" number that silently includes unknown-size
  history stores without labelling it.
- Cleaning while another process is actively writing sessions, without a
  retention guard.
