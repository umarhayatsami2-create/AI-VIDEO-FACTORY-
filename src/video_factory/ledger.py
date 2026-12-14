"""Small SQLite ledger for production runs and discovered topics."""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class Ledger:
    """Persist run status and topic deduplication across executions."""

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
                """
            )

    def start_run(self, stage: str = "research") -> int:
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO runs(started_at, status, stage) VALUES (?, ?, ?)",
                (datetime.now(timezone.utc).isoformat(), "running", stage),
            )
            return int(cursor.lastrowid)

    def finish_run(self, run_id: int, status: str, message: str = "") -> None:
        if status not in {"success", "partial", "failed"}:
            raise ValueError("status must be success, partial, or failed")
        with self._connect() as db:
            db.execute(
                """UPDATE runs SET finished_at = ?, status = ?, message = ?
                   WHERE run_id = ?""",
                (datetime.now(timezone.utc).isoformat(), status, message, run_id),
            )

    @staticmethod
    def topic_id(url: str, title: str) -> str:
        identity = url.strip() or title.strip().casefold()
        return hashlib.sha256(identity.encode("utf-8")).hexdigest()

    def add_topic(
        self, title: str, url: str, source: str, published_at: str | None = None
    ) -> bool:
        clean_title = title.strip()
        clean_url = url.strip()
        if not clean_title or not clean_url:
            return False
        topic_id = self.topic_id(clean_url, clean_title)
        with self._connect() as db:
            cursor = db.execute(
                """INSERT OR IGNORE INTO topics
                   (topic_id, title, url, source, published_at, discovered_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    topic_id,
                    clean_title,
                    clean_url,
                    source,
                    published_at,
                    datetime.now(timezone.utc).isoformat(),
                ),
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
