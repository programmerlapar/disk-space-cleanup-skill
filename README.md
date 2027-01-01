# disk-space-cleanup-skill

**An AI agent skill + prompt command that finds what is filling your disk and builds a safe, one-command cleanup tool for macOS, Linux, and Windows.**

When your Mac or PC is out of storage (`ENOSPC`, "no space left on device",
"database or disk is full", low disk space), an agent using this skill audits
the machine read-only, separates regenerable caches from real user data, and
generates a guarded cleanup CLI with a premium terminal experience — then you
run it with one command.

> **Search terms:** disk space cleanup, free up disk space, storage cleanup,
> disk cleanup script, cache cleanup, ENOSPC fix, "no space left on device",
> macOS disk cleanup, Linux disk cleanup, Windows disk cleanup, AI agent skill,
> OpenCode skill, Claude Code skill, one-click cleanup launcher.

## What it does

1. **Inspects** your machine — disk free/total, biggest home and app-data
   consumers, package-manager caches, model/runtime downloads, history stores,
   old app versions, VM disks, and what regrows fastest.
2. **Classifies** every candidate:
   - **Safe cache** → cleaned by default (regenerated on demand, no user data).
   - **Opt-in / destructive** → history, logs, stale worktrees, `node_modules`,
     `docker system prune`. Requires an explicit flag.
   - **Never touch** → Photos, Documents, keys, browser profiles, Mail,
     Messages, system directories.
3. **Generates** a single command (for example `clean-storage`) tailored to
   that machine, built with the states below.
4. **Verifies** it on a throwaway fixture before you run anything for real.

## Generated command experience

```
Disk   1.3 GB free of 228 GB  (99% used)
! Low disk space.

Plan
  ✓ yarn-cache               5.9 GB  Yarn package cache (rebuilt on next install)
  ✓ npm-cache                1.0 GB  npm cache and npx store
  ✓ qmd-models               2.1 GB  QMD models (re-downloaded on next query)
  ! opencode-sessions             —  Old opencode sessions (history lost)
    993 sessions untouched for 30+ days · database 12 GB

Total known reclaimable     14 GB

? Clean 7 target(s) and reclaim up to 14 GB? [y/N]
```

| State | Behaviour |
| --- | --- |
| Scan | Honest spinner per target; broken targets show as unavailable, not fatal |
| Plan | Exact measured sizes, disk health, low/critical-space warning |
| Confirm | `[y/N]` default-no; non-TTY without `--yes` exits 2 and deletes nothing |
| Irreversible | Lists exactly what will be lost and requires typing `DELETE` |
| Progress | One line per target, real freed bytes, no fake percentages |
| Summary | Total freed + disk free before → after |
| Errors | Per-target failure isolation, clear reason, exit 1 |
| Interrupt | Ctrl-C leaves completed removals stated, remaining targets untouched |
| Empty / dry-run / JSON | "Already clean", `--dry-run`, `--json` for automation |

### Flags

```bash
clean-storage --dry-run              # preview safe caches, delete nothing
clean-storage                        # confirm + clean safe caches
clean-storage --all --dry-run        # preview opt-ins too
clean-storage --all                  # safe + opt-ins (typed DELETE required)
clean-storage --opencode-days 30     # prune old history + SQLite VACUUM
clean-storage --yes                  # non-interactive, selected targets only
clean-storage --json --yes           # machine-readable output
```

## Safety model

- The audit never deletes anything.
- Safe defaults are regenerable caches only.
- Destructive targets are opt-in, age-limited (default 30 days), and need a
  typed `DELETE` interactively.
- Every deletion is guarded to stay under the home directory; symlinks are
  never followed.
- History stores are pruned by age, keeping recent/active sessions, with
  foreign-key cascade, WAL checkpoint and `VACUUM` so the database actually
  shrinks.
- `VACUUM` is deferred when the disk is too full; caches come first.
- The generated script is tested against a fake home fixture before real use.

## Installation

### OpenCode

Copy the skill and command into your OpenCode config:

```bash
cp -R skills/disk-space-cleanup ~/.config/opencode/skills/
cp commands/clean-disk.md ~/.config/opencode/command/
```

Or reference this repository's `skills/` folder in `opencode.jsonc`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "skills": { "paths": ["/absolute/path/to/disk-space-cleanup-skill/skills"] }
}
```

Restart OpenCode to load the new skill and command, then run:

```
/clean-disk
```

### Claude Code and other agents

Copy `skills/disk-space-cleanup/` into your agent's skills directory (for
example `~/.claude/skills/disk-space-cleanup/`), or paste the prompt from
[`commands/clean-disk.md`](commands/clean-disk.md) into any agent chat.

### Natural language

Without any command, these requests trigger the skill:

- "my disk is full"
- "I keep running out of storage"
- "free up disk space on my Mac"
- "ENOSPC no space left on device"
- "create a cleanup script for this machine"

## Repository layout

```
disk-space-cleanup-skill/
├── skills/disk-space-cleanup/
│   ├── SKILL.md                      # workflow + rules
│   └── references/
│       ├── platforms.md              # macOS / Linux / Windows inspection + targets
│       └── script-contract.md        # CLI states, flags, guards, verification
├── commands/clean-disk.md            # /clean-disk prompt command
├── examples/
│   ├── clean-storage                 # reference implementation (Python 3, stdlib only)
│   └── test_clean_storage.py         # fixture tests (temp HOME, no real data)
├── LICENSE
└── README.md
```

Run the reference tests (they use a throwaway home directory and never touch
real data):

```bash
python3 examples/test_clean_storage.py
```

The reference implementation in [`examples/clean-storage`](examples/clean-storage)
is the script generated for a real developer Mac (opencode, yarn, npm, QMD,
Codex, LM Studio, Chrome updater, Discord, Cursor worktrees, Docker). Use it as
a starting point — the skill generates a machine-specific version.

## License

[MIT](LICENSE)
