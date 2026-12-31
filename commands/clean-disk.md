---
description: Audit disk space on this machine, find safe-to-clear caches, and generate a guarded one-command cleanup tool
---

Load and follow the `disk-space-cleanup` skill.

$ARGUMENTS

Scope the work:

1. Start read-only. Detect the OS and inspect disk usage, the biggest consumers,
   and which targets regrow (caches, app data, history stores, runtime/model
   downloads, old app versions).
2. Classify every candidate as a safe cache, opt-in/destructive, or never-touch.
   Report measured sizes and what regrows quickly.
3. Do not delete anything during the audit.
4. Generate a single cleanup command tailored to this machine (build paths from
   the home directory at runtime; never hardcode another machine's layout). It
   must implement the states and safety guards in
   `references/script-contract.md`: scan → plan → confirm → clean → summary,
   `--dry-run`, safe defaults, explicit opt-in flags for destructive targets,
   typed `DELETE` confirmation for irreversible removal, honest per-target
   progress, error isolation, interrupt handling, and a non-TTY gate.
5. Install it as a single-word command (executable + PATH symlink) and add an
   optional one-click launcher for this OS when useful.
6. Verify it against a throwaway fixture (temporary home + fake caches/SQLite
   data): `--dry-run`, `--json`, non-TTY gate exit code, interactive prompts,
   and actual cleanup of a copied fixture. Never test deletion on real data.
7. Finish by reporting the findings, the command path, the exact `--dry-run`
   invocation, what was excluded, and any remaining risks. Do not run the real
   cleanup without approval.
