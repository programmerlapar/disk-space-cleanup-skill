#!/usr/bin/env python3
"""Fixture tests for the reference clean-storage implementation.

Every test runs the script against a throwaway HOME directory, never real
user data. Run:

    python3 examples/test_clean_storage.py
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "clean-storage"

OPENCODE_SCHEMA = """
CREATE TABLE session(id TEXT PRIMARY KEY, time_updated INTEGER NOT NULL);
CREATE TABLE event_sequence(aggregate_id TEXT PRIMARY KEY);
CREATE TABLE event(id TEXT PRIMARY KEY,
    aggregate_id TEXT NOT NULL REFERENCES event_sequence(aggregate_id) ON DELETE CASCADE,
    data TEXT);
CREATE TABLE message(id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES session(id) ON DELETE CASCADE);
CREATE TABLE part(id TEXT PRIMARY KEY,
    message_id TEXT NOT NULL REFERENCES message(id) ON DELETE CASCADE,
    session_id TEXT NOT NULL, data TEXT);
CREATE TABLE todo(session_id TEXT NOT NULL REFERENCES session(id) ON DELETE CASCADE,
    content TEXT);
CREATE TABLE session_message(id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES session(id) ON DELETE CASCADE);
CREATE TABLE session_input(id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES session(id) ON DELETE CASCADE);
CREATE TABLE session_context_epoch(id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES session(id) ON DELETE CASCADE);
CREATE TABLE session_share(id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES session(id) ON DELETE CASCADE);
"""


def write_file(path: Path, size: int = 4096) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)


def age_path(path: Path, days: int) -> None:
    stamp = time.time() - days * 86400
    for candidate in [path, *path.rglob("*")]:
        os.utime(candidate, (stamp, stamp))


def build_home() -> Path:
    home = Path(tempfile.mkdtemp(prefix="clean-storage-test-"))
    write_file(home / ".yarn/berry/cache/pkg.zip")
    write_file(home / ".npm/_cacache/index")
    write_file(home / ".npm/_npx/module")
    write_file(home / ".cache/qmd/models/model.gguf")
    write_file(home / ".cache/codex-runtimes/runtime.bin")
    write_file(home / "Library/Application Support/Google/GoogleUpdater/crx_cache/ext.crx")
    write_file(home / "Library/Application Support/Google/GoogleUpdater/updater.log.old")
    write_file(home / ".lmstudio/extensions/backends/llama.bin")
    write_file(home / "Library/Application Support/discord/app-0.0.424/old.bin")
    write_file(home / "Library/Application Support/discord/app-0.0.425/new.bin", 1024)
    return home


def build_opencode(home: Path) -> Path:
    db = home / ".local/share/opencode/opencode.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db)
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript(OPENCODE_SCHEMA)
    now = int(time.time() * 1000)
    old = now - 60 * 86400 * 1000
    for sid, updated in (("ses_old", old), ("ses_new", now)):
        con.execute("INSERT INTO session VALUES (?, ?)", (sid, updated))
        con.execute("INSERT INTO event_sequence VALUES (?)", (sid,))
        con.execute("INSERT INTO event VALUES (?, ?, ?)", (sid + "_e", sid, "y" * 200_000))
        con.execute("INSERT INTO message VALUES (?, ?)", (sid + "_m", sid))
        con.execute(
            "INSERT INTO part VALUES (?, ?, ?, ?)",
            (sid + "_p", sid + "_m", sid, "x" * 200_000),
        )
        con.execute("INSERT INTO todo VALUES (?, ?)", (sid, "t"))
        for table in ("session_message", "session_input", "session_context_epoch", "session_share"):
            con.execute(f"INSERT INTO {table} VALUES (?, ?)", (sid + "_r", sid))
    con.commit()
    con.close()
    return db


def run(home: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    env.pop("NO_COLOR", None)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=120,
    )


class CleanStorageTests(unittest.TestCase):
    def setUp(self):
        self.home = build_home()
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)

    def test_version_and_help(self):
        version = run(self.home, "--version")
        self.assertEqual(version.returncode, 0, version.stderr)
        self.assertIn("clean-storage", version.stdout)
        help_result = run(self.home, "--help")
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("--dry-run", help_result.stdout)

    def test_dry_run_json_deletes_nothing(self):
        result = run(self.home, "--dry-run", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(data["dry_run"])
        self.assertEqual(data["freed_total"], 0)
        self.assertTrue(all(t["status"] == "would_clean" for t in data["targets"]))
        self.assertTrue((self.home / ".yarn/berry/cache/pkg.zip").exists())

    def test_non_tty_confirmation_gate(self):
        result = run(self.home)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Confirmation required", result.stdout)
        self.assertTrue((self.home / ".yarn/berry/cache/pkg.zip").exists())

    def test_unknown_target_errors(self):
        result = run(self.home, "--include", "nope", "--dry-run")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unknown target", result.stderr + result.stdout)

    def test_safe_caches_cleaned_and_old_discord_removed(self):
        result = run(self.home, "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for relative in (
            ".yarn/berry/cache/pkg.zip",
            ".npm/_cacache",
            ".npm/_npx",
            ".cache/qmd/models/model.gguf",
            ".cache/codex-runtimes/runtime.bin",
            "Library/Application Support/Google/GoogleUpdater/crx_cache/ext.crx",
            "Library/Application Support/Google/GoogleUpdater/updater.log.old",
            ".lmstudio/extensions/backends/llama.bin",
            "Library/Application Support/discord/app-0.0.424",
        ):
            self.assertFalse((self.home / relative).exists(), relative)
        self.assertTrue(
            (self.home / "Library/Application Support/discord/app-0.0.425/new.bin").exists()
        )

    def test_skip_leaves_target_untouched(self):
        result = run(self.home, "--yes", "--skip", "yarn-cache")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.home / ".yarn/berry/cache/pkg.zip").exists())
        self.assertFalse((self.home / ".npm/_cacache").exists())

    def test_second_run_is_already_clean(self):
        run(self.home, "--yes")
        result = run(self.home, "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Already clean", result.stdout)

    def test_age_based_opt_ins_prune_only_old(self):
        old_log = self.home / ".codex/sessions/2025/01/01/old.jsonl"
        new_log = self.home / ".codex/sessions/2026/12/31/new.jsonl"
        write_file(old_log)
        write_file(new_log)
        age_path(old_log, 60)
        worktree = self.home / ".cursor/worktrees/proj/stale"
        write_file(worktree / "file.txt")
        age_path(worktree, 120)
        fresh = self.home / ".cursor/worktrees/proj/fresh"
        write_file(fresh / "file.txt")

        result = run(
            self.home, "--codex-days", "30", "--worktrees-days", "90", "--yes"
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(old_log.exists())
        self.assertTrue(new_log.exists())
        self.assertFalse(worktree.exists())
        self.assertTrue((fresh / "file.txt").exists())

    def test_opencode_prune_keeps_recent_and_compacts(self):
        db = build_opencode(self.home)
        before = db.stat().st_size

        result = run(self.home, "--opencode-days", "30", "--yes", "--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        target = next(t for t in data["targets"] if t["key"] == "opencode-sessions")
        self.assertEqual(target["status"], "cleaned")
        self.assertGreater(target["freed"], 0)
        self.assertLess(db.stat().st_size, before)

        con = sqlite3.connect(db)
        try:
            self.assertEqual(
                con.execute("SELECT id FROM session ORDER BY id").fetchall(),
                [("ses_new",)],
            )
            self.assertEqual(con.execute("SELECT COUNT(*) FROM event").fetchone()[0], 1)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM part").fetchone()[0], 1)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM todo").fetchone()[0], 1)
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
