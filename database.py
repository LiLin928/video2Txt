import sqlite3
import threading
from datetime import datetime


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._local = threading.local()

    @property
    def conn(self):
        if not hasattr(self._local, "conn") or self._local.conn is None:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            self._local.conn = conn
        return self._local.conn

    def init_db(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                video_path TEXT,
                result_path TEXT,
                source_lang TEXT,
                status TEXT DEFAULT 'pending',
                progress INTEGER DEFAULT 0,
                stage TEXT DEFAULT '',
                current_segment TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                subtitle_type TEXT DEFAULT 'soft',
                subtitle_style TEXT DEFAULT 'simple',
                subtitle_distance INTEGER DEFAULT 10,
                srt_path TEXT,
                hard_video_path TEXT
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );
        """)
        self.conn.commit()

        # Migration: Add new columns if they don't exist
        existing_columns = self.conn.execute(
            "PRAGMA table_info(tasks)"
        ).fetchall()
        column_names = {col[1] for col in existing_columns}

        migrations = [
            ("subtitle_type", "TEXT DEFAULT 'soft'"),
            ("subtitle_style", "TEXT DEFAULT 'simple'"),
            ("subtitle_distance", "INTEGER DEFAULT 10"),
            ("srt_path", "TEXT"),
            ("hard_video_path", "TEXT"),
        ]

        for col_name, col_def in migrations:
            if col_name not in column_names:
                self.conn.execute(f"ALTER TABLE tasks ADD COLUMN {col_name} {col_def}")
        self.conn.commit()

    def create_task(self, filename: str, video_path: str, subtitle_type: str = None,
                    subtitle_style: str = None, subtitle_distance: int = None) -> str:
        import uuid
        task_id = uuid.uuid4().hex[:8]
        self.conn.execute(
            """INSERT INTO tasks (id, filename, video_path, subtitle_type, subtitle_style, subtitle_distance)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (task_id, filename, video_path, subtitle_type, subtitle_style, subtitle_distance),
        )
        self.conn.commit()
        return task_id

    def get_task(self, task_id: str) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        return dict(row) if row else None

    def update_task(self, task_id: str, **kwargs):
        if not kwargs:
            return
        sets = ", ".join(f"{k} = ?" for k in kwargs)
        values = list(kwargs.values()) + [task_id]
        self.conn.execute(
            f"UPDATE tasks SET {sets} WHERE id = ?", values
        )
        self.conn.commit()

    def delete_task(self, task_id: str):
        self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()

    def get_all_tasks(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def set_setting(self, key: str, value: str):
        self.conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, value),
        )
        self.conn.commit()

    def get_setting(self, key: str, default: str = "") -> str:
        row = self.conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    def execute(self, sql: str, params=()):
        return self.conn.execute(sql, params)

    def close(self):
        if hasattr(self._local, "conn") and self._local.conn:
            self._local.conn.close()
            self._local.conn = None
