"""SQLite ledger for research, production runs, topics, and script approvals."""
from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Ledger:
    """Persist runs, topics, and human-approved narration."""

    def __init__(self, path: Path = Path("data/factory.sqlite3")) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    status TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    message TEXT
                );
                CREATE TABLE IF NOT EXISTS topics (
                    topic_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL,
                    source TEXT NOT NULL,
                    published_at TEXT,
                    discovered_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS scripts (
                    script_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    source_url TEXT NOT NULL,
                    content TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('pending_review', 'approved', 'rejected')),
                    created_at TEXT NOT NULL,
                    reviewed_at TEXT,
                    review_note TEXT NOT NULL DEFAULT '',
                    approved_narration TEXT NOT NULL DEFAULT ''
                );
                """
            )
            columns = {row["name"] for row in db.execute("PRAGMA table_info(scripts)")}
            if "approved_narration" not in columns:
                db.execute(
                    "ALTER TABLE scripts ADD COLUMN approved_narration TEXT NOT NULL DEFAULT ''"
                )

    def start_run(self, stage: str = "research") -> int:
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO runs(started_at, status, stage) VALUES (?, ?, ?)",
                (_now(), "running", stage),
            )
            return int(cursor.lastrowid)

    def finish_run(self, run_id: int, status: str, message: str = "") -> None:
        if status not in {"success", "partial", "failed"}:
            raise ValueError("status must be success, partial, or failed")
        with self._connect() as db:
            db.execute(
                "UPDATE runs SET finished_at = ?, status = ?, message = ? WHERE run_id = ?",
                (_now(), status, message, run_id),
            )

    @staticmethod
    def topic_id(url: str, title: str) -> str:
        identity = url.strip() or title.strip().casefold()
        return hashlib.sha256(identity.encode("utf-8")).hexdigest()

    def add_topic(
        self, title: str, url: str, source: str, published_at: str | None = None
    ) -> bool:
        clean_title, clean_url = title.strip(), url.strip()
        if not clean_title or not clean_url:
            return False
        with self._connect() as db:
            cursor = db.execute(
                """INSERT OR IGNORE INTO topics
                   (topic_id, title, url, source, published_at, discovered_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (self.topic_id(clean_url, clean_title), clean_title, clean_url,
                 source, published_at, _now()),
            )
            return cursor.rowcount == 1

    def recent_topics(self, limit: int = 30) -> list[dict[str, str | None]]:
        with self._connect() as db:
            rows = db.execute(
                """SELECT title, url, source, published_at, discovered_at
                   FROM topics ORDER BY discovered_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def has_script_for_source(self, source_url: str) -> bool:
        """Return whether this source already has a saved draft or reviewed script."""
        with self._connect() as db:
            row = db.execute(
                "SELECT 1 FROM scripts WHERE source_url = ? LIMIT 1", (source_url,)
            ).fetchone()
        return row is not None

    def pending_scripts(self, limit: int = 50) -> list[dict[str, str | int]]:
        """List scripts awaiting human review, oldest first."""
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._connect() as db:
            rows = db.execute(
                """SELECT script_id, title, source_url, status, created_at
                   FROM scripts WHERE status = 'pending_review'
                   ORDER BY created_at ASC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def save_script_draft(self, title: str, source_url: str, content: str) -> int:
        if not title.strip() or not source_url.startswith("https://") or not content.strip():
            raise ValueError("A title, HTTPS source URL, and non-empty script are required")
        with self._connect() as db:
            cursor = db.execute(
                """INSERT INTO scripts
                   (title, source_url, content, status, created_at)
                   VALUES (?, ?, ?, 'pending_review', ?)""",
                (title.strip(), source_url, content, _now()),
            )
            return int(cursor.lastrowid)

    def get_script(self, script_id: int) -> dict[str, str | int] | None:
        with self._connect() as db:
            row = db.execute(
                """SELECT script_id, title, source_url, content, status,
                          created_at, reviewed_at, review_note, approved_narration
                   FROM scripts WHERE script_id = ?""",
                (script_id,),
            ).fetchone()
        return dict(row) if row else None

    def review_script(
        self, script_id: int, decision: str, note: str = "",
        approved_narration: str = "",
    ) -> None:
        if decision not in {"approved", "rejected"}:
            raise ValueError("decision must be approved or rejected")
        narration = approved_narration.strip() if decision == "approved" else ""
        if decision == "approved" and not narration:
            raise ValueError("Approved scripts require final narration text")
        with self._connect() as db:
            row = db.execute(
                "SELECT status FROM scripts WHERE script_id = ?", (script_id,)
            ).fetchone()
            if row is None:
                raise ValueError(f"Script {script_id} does not exist")
            if row["status"] != "pending_review":
                raise ValueError(
                    f"Script {script_id} has already been reviewed ({row['status']}); "
                    "a new draft is required for another decision"
                )
            db.execute(
                """UPDATE scripts SET status = ?, reviewed_at = ?, review_note = ?,
                   approved_narration = ? WHERE script_id = ?""",
                (decision, _now(), note.strip(), narration, script_id),
            )

    def require_approved_script(self, script_id: int) -> dict[str, str | int]:
        script = self.get_script(script_id)
        if script is None:
            raise ValueError(f"Script {script_id} does not exist")
        if script["status"] != "approved":
            raise PermissionError(
                f"Script {script_id} is {script['status']}; human approval is required"
            )
        if not str(script["approved_narration"]).strip():
            raise PermissionError(f"Script {script_id} has no approved narration text")
        return script
