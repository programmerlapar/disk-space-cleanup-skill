# Generated cleanup command contract

The generated tool must be predictable, safe, and pleasant to run. Treat this
as the definition of done for the script.

## Required CLI surface

| Flag | Behaviour |
| --- | --- |
| `--dry-run` / `-n` | Scan and show the plan; delete nothing. Exit 0. |
| `--yes` / `-y` | Skip confirmation. Explicit opt-in flags are still required for destructive targets. |
| Opt-in flags | One flag per destructive target (e.g. `--opencode-days N`, `--codex-days N`, `--worktrees-days N`, `--dev-deps`, `--docker`) plus `--all` for all defaults. |
| `--include LIST` / `--skip LIST` | Comma-separated target keys for selective runs. Unknown keys must error clearly. |
| `--json` | Machine-readable output. Require `--yes` to execute or `--dry-run` to preview. |
| `--no-color` | Disable ANSI colours. Also honour `NO_COLOR` and non-TTY output. |
| `--version` / `-h` | Print version / help and exit 0. |

Defaults: only the safe cache set runs. All destructive targets require explicit
selection.

## States and transitions

| State | Contract |
| --- | --- |
| initial / scan | Show disk free/used and scan each selected target. A broken target must not abort the scan; show it as unavailable with a reason. |
| plan | Per-target row with size, short note, and a `!` marker for destructive items. Show total known reclaimable. Warn when free space is low (<5 GB) or critical (<1 GB). |
| confirm | Interactive `[y/N]` (default no). Non-TTY without `--yes` refuses with exit code 2 and deletes nothing. |
| destructive confirm | List exactly what will be lost (count/detail) and require typing `DELETE`. Declining skips destructive targets but still cleans the safe ones. |
| loading | Honest one-line spinner per target; no invented percentages. Output must be clean when piped (no lingering spinner text). |
| success | Per-target result line with freed size, then a summary: total freed + disk free before → after. |
| empty | "Already clean" with disk free shown; exit 0. |
| error | Per-target failures show a plain reason and the run continues; exit 1 if any failed. A failure in measurement shows the target as unavailable. |
| interrupted | Ctrl-C stops and reports that completed removals are permanent and remaining targets were untouched; exit 130. |
| dry-run | Never deletes. Shows the plan and exit 0. |
| JSON | Quiet human output; structured scan/execute payloads with per-target status (`blocked`, `clean`, `would_clean`, `cleaned`, `failed`, `skipped`). |

## Safety guards

- Guard every deletion: resolve the target's parent and refuse if it is not the
  home directory or beneath it. Never target the home directory or `/`.
- Use `lstat`; never follow symlinks. Deleting a symlink removes only the link.
- Measure before and after per target and report measured bytes, not estimates,
  for freed space (history stores may be `—` in the plan until compacted).
- Age-based history pruning must exclude anything updated within the retention
  window (default at least 30 days; validate positive integers). Never touch
  the active session.
- Isolate per-target failures; continue and report. Never claim success for a
  failed target.
- Run safe caches before compaction-heavy targets. Do not require `sudo` by
  default.
- Do not delete user data, browser profiles, keychains, or system-managed dirs.

## SQLite history stores

Append-only logs and session history grow quickly. Remove them safely:

1. Find the store's sessions/aggregates older than the cutoff and keep recent.
2. Enable foreign keys (`PRAGMA foreign_keys=ON`) and delete child rows in
   dependency order, or rely on declared `ON DELETE CASCADE` constraints.
   Delete the session's event-aggregate row too if events are stored under a
   separate `event_sequence` key.
3. Chunk the deletes (e.g. 50 sessions per transaction), commit each chunk, and
   run `PRAGMA wal_checkpoint(PASSIVE)` between chunks to bound WAL growth.
4. After committing, run `PRAGMA wal_checkpoint(TRUNCATE)` and then `VACUUM`.
5. `DELETE` alone does not shrink the database file. `VACUUM` needs roughly the
   final database size in free temp space — clean caches first; if the disk is
   critically full, do not attempt it yet.
6. Set a busy timeout and handle `SQLITE_BUSY`. If `VACUUM` cannot run, report
   that the deletions succeeded but compaction needs a rerun with the app
   closed — do not pretend the space was reclaimed.

## Output style

- Symbols plus text (never colour alone), ASCII fallback when the terminal
  encoding cannot represent the symbols.
- Spinner only on a TTY; plain result lines when piped; silent when `--json`.
- Clear, reusable error messages that say what failed and what the next action is.
- No fake progress, no false "undo" promise for irreversible deletions, and no
  "reclaimed" claim before the operation actually reports it.

## Launchers and installation

- Write the script under a user-owned directory, make it executable, and
  symlink it into a PATH directory (e.g. `~/.local/bin`) so it is a single word.
- Optional one-click launcher (macOS `.command`, Windows `.cmd`, Linux
  `.desktop`) calls the interactive CLI so confirmation and safety stay intact.
- Never commit a generated machine-specific script with secrets, tokens, or
  absolute personal paths into a public repository.

## Verification checklist

Run against a throwaway fixture (`HOME`/`%USERPROFILE%` set to a temp directory
with fake caches and a fake SQLite DB) before touching the real machine:

- [ ] Safe targets emptied; freed sizes measured.
- [ ] Old session removed, recent session kept; child rows cascaded correctly.
- [ ] Database file shrank after `VACUUM`.
- [ ] Newest app version kept while older versions removed.
- [ ] Age-based logs/worktrees pruned only beyond the cutoff.
- [ ] `--dry-run` deletes nothing.
- [ ] `--json` produces valid output with correct statuses.
- [ ] Non-TTY without `--yes` exits 2 and deletes nothing.
- [ ] Unknown target / invalid args produce a clear error.
- [ ] Interactive pseudo-terminal flow: `[y/N]`, typed `DELETE`, decline path.
- [ ] `--help`, `--version`, and a syntax/compile check pass.
- [ ] On the real machine: run `--dry-run` and report the plan; only clean with
      user approval.
