from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from .models import QueueItem

SCHEMA = """
CREATE TABLE IF NOT EXISTS queue (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  file_path TEXT NOT NULL,
  file_hash TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  description TEXT DEFAULT '',
  tags TEXT DEFAULT '[]',
  topic_key TEXT DEFAULT '',
  publish_at TEXT,
  privacy TEXT DEFAULT 'private',
  thumbnail_path TEXT,
  pinned_comment TEXT DEFAULT '',
  status TEXT DEFAULT 'queued',
  approved INTEGER DEFAULT 0,
  youtube_video_id TEXT,
  error TEXT,
  created_at TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS audit (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  at TEXT NOT NULL,
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  detail TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS comment_actions (
  comment_id TEXT PRIMARY KEY,
  video_id TEXT DEFAULT '',
  kind TEXT DEFAULT '',
  action TEXT DEFAULT '',
  reply TEXT DEFAULT '',
  status TEXT DEFAULT 'draft',
  created_at TEXT
);
CREATE TABLE IF NOT EXISTS topics (
  topic_key TEXT PRIMARY KEY,
  title TEXT,
  used_at TEXT
);
"""


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def topic_key(text: str) -> str:
    """Normalise a topic/title so the same story is never uploaded twice."""
    words = [w.strip(".,!?#|()[]\"'").lower() for w in text.split()]
    stop = {"the", "a", "an", "ka", "ki", "ke", "mein", "hai", "shorts", "cricket"}
    return "-".join(w for w in words if w and w not in stop)[:120]


class Store:
    def __init__(self, db_path: str):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        with self._conn() as c:
            c.executescript(SCHEMA)

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def audit(self, actor: str, action: str, detail: str = "") -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
                (self._now(), actor, action, detail[:2000]),
            )

    def add_item(self, item: QueueItem) -> QueueItem:
        now = self._now()
        with self._conn() as c:
            cur = c.execute(
                """INSERT INTO queue(file_path,file_hash,title,description,tags,topic_key,
                   publish_at,privacy,thumbnail_path,pinned_comment,status,approved,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(file_hash) DO UPDATE SET title=excluded.title,
                     description=excluded.description, tags=excluded.tags,
                     publish_at=excluded.publish_at, updated_at=excluded.updated_at""",
                (
                    item.file_path, item.file_hash, item.title, item.description,
                    json.dumps(item.tags), item.topic_key or topic_key(item.title),
                    item.publish_at, item.privacy, item.thumbnail_path,
                    item.pinned_comment, item.status, int(item.approved), now, now,
                ),
            )
            row = c.execute("SELECT * FROM queue WHERE file_hash=?", (item.file_hash,)).fetchone()
        return self._to_item(row)

    def get_item(self, item_id: int) -> Optional[QueueItem]:
        with self._conn() as c:
            row = c.execute("SELECT * FROM queue WHERE id=?", (item_id,)).fetchone()
        return self._to_item(row) if row else None

    def list_items(self, status: Optional[str] = None) -> list[QueueItem]:
        q = "SELECT * FROM queue"
        args: tuple[Any, ...] = ()
        if status:
            q += " WHERE status=?"
            args = (status,)
        q += " ORDER BY COALESCE(publish_at, created_at)"
        with self._conn() as c:
            rows = c.execute(q, args).fetchall()
        return [self._to_item(r) for r in rows]

    def update_item(self, item_id: int, **fields: Any) -> Optional[QueueItem]:
        if not fields:
            return self.get_item(item_id)
        fields["updated_at"] = self._now()
        if "tags" in fields and not isinstance(fields["tags"], str):
            fields["tags"] = json.dumps(fields["tags"])
        if "approved" in fields:
            fields["approved"] = int(bool(fields["approved"]))
        cols = ", ".join(f"{k}=?" for k in fields)
        with self._conn() as c:
            c.execute(f"UPDATE queue SET {cols} WHERE id=?", (*fields.values(), item_id))
        return self.get_item(item_id)

    def topic_used(self, key: str) -> bool:
        with self._conn() as c:
            row = c.execute("SELECT 1 FROM topics WHERE topic_key=?", (key,)).fetchone()
            if row:
                return True
            row = c.execute(
                "SELECT 1 FROM queue WHERE topic_key=? AND status IN ('scheduled','published','uploading')",
                (key,),
            ).fetchone()
        return row is not None

    def mark_topic_used(self, key: str, title: str) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT OR REPLACE INTO topics(topic_key,title,used_at) VALUES(?,?,?)",
                (key, title, self._now()),
            )

    def audit_log(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM audit ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def record_comment_action(self, comment_id: str, video_id: str, kind: str,
                              action: str, reply: str = "", status: str = "draft") -> dict[str, Any]:
        with self._conn() as c:
            c.execute(
                """INSERT INTO comment_actions(comment_id,video_id,kind,action,reply,status,created_at)
                   VALUES(?,?,?,?,?,?,?)
                   ON CONFLICT(comment_id) DO UPDATE SET kind=excluded.kind,
                     action=excluded.action, reply=excluded.reply, status=excluded.status""",
                (comment_id, video_id, kind, action, reply, status, self._now()))
            row = c.execute("SELECT * FROM comment_actions WHERE comment_id=?",
                            (comment_id,)).fetchone()
        return dict(row)

    def comment_seen(self, comment_id: str) -> bool:
        with self._conn() as c:
            return c.execute("SELECT 1 FROM comment_actions WHERE comment_id=?",
                             (comment_id,)).fetchone() is not None

    def list_comment_drafts(self, status: str = "draft", limit: int = 50) -> list[dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM comment_actions WHERE status=? ORDER BY created_at DESC LIMIT ?",
                (status, limit)).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def _to_item(row: sqlite3.Row) -> QueueItem:
        d = dict(row)
        d["tags"] = json.loads(d.get("tags") or "[]")
        d["approved"] = bool(d.get("approved"))
        return QueueItem(**d)
