"""Explicit opt-in SQLite memory store.

No automatic capture, cloud sync, embeddings, or hidden profiling. Callers must
pass enabled=True for every operation. Memory is scoped by caller-provided user
namespace and can be individually or completely deleted.
"""
from __future__ import annotations
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

class MemoryDisabledError(PermissionError):
    pass

class LocalMemoryStore:
    def __init__(self, database_path):
        self.database_path = str(database_path)
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS memories (
                user_id TEXT NOT NULL, memory_key TEXT NOT NULL,
                memory_value TEXT NOT NULL, created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                PRIMARY KEY(user_id, memory_key))""")

    @contextmanager
    def _connection(self):
        db = sqlite3.connect(self.database_path, timeout=5)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _authorize(enabled, user_id):
        if enabled is not True:
            raise MemoryDisabledError("Persistent memory is disabled; explicit opt-in is required")
        if not isinstance(user_id, str) or not user_id.strip() or len(user_id) > 128:
            raise ValueError("user_id must be a non-empty namespace of at most 128 characters")

    def put(self, user_id, key, value, *, enabled=False):
        self._authorize(enabled, user_id)
        if not isinstance(key, str) or not key.strip() or len(key) > 128:
            raise ValueError("key must be a non-empty string of at most 128 characters")
        if not isinstance(value, str) or not value.strip() or len(value) > 4000:
            raise ValueError("value must be a non-empty string of at most 4000 characters")
        now = time.time()
        with self._connection() as db:
            db.execute("""INSERT INTO memories VALUES(?,?,?,?,?)
                ON CONFLICT(user_id,memory_key) DO UPDATE SET
                memory_value=excluded.memory_value, updated_at=excluded.updated_at""",
                (user_id, key, value, now, now))
        return {"saved": True, "key": key}

    def get(self, user_id, key, *, enabled=False):
        self._authorize(enabled, user_id)
        with self._connection() as db:
            row = db.execute("SELECT memory_value, updated_at FROM memories WHERE user_id=? AND memory_key=?",
                             (user_id, key)).fetchone()
        return None if row is None else {"key": key, "value": row[0], "updated_at": row[1]}

    def list_keys(self, user_id, *, enabled=False):
        self._authorize(enabled, user_id)
        with self._connection() as db:
            rows = db.execute("SELECT memory_key FROM memories WHERE user_id=? ORDER BY memory_key",
                              (user_id,)).fetchall()
        return [row[0] for row in rows]

    def delete(self, user_id, key, *, enabled=False):
        self._authorize(enabled, user_id)
        with self._connection() as db:
            cursor = db.execute("DELETE FROM memories WHERE user_id=? AND memory_key=?", (user_id, key))
        return {"deleted": cursor.rowcount == 1}

    def clear(self, user_id, *, enabled=False):
        self._authorize(enabled, user_id)
        with self._connection() as db:
            cursor = db.execute("DELETE FROM memories WHERE user_id=?", (user_id,))
        return {"deleted_count": cursor.rowcount}
