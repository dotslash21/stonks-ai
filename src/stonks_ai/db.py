"""
Database layer for Stonks AI.
Handles multi-session conversation persistence using SQLite.
User profile / risk preferences are managed by CrewAI's built-in memory.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / "stonks_ai.db"


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize all required tables on first run."""
    with _get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                name      TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                role       TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
                content    TEXT NOT NULL,
                timestamp  TEXT NOT NULL
            );
        """)
        conn.commit()


# ── Session helpers ────────────────────────────────────────────────────────────


def get_sessions() -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT id, name, created_at FROM sessions ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def create_session(name: str) -> int:
    """Create a new chat session and return its id."""
    ts = datetime.now().isoformat()
    with _get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO sessions (name, created_at) VALUES (?, ?)", (name, ts)
        )
        conn.commit()
        return cur.lastrowid  # type: ignore[return-value]


def rename_session(session_id: int, name: str) -> None:
    with _get_conn() as conn:
        conn.execute("UPDATE sessions SET name=? WHERE id=?", (name, session_id))
        conn.commit()


def delete_session(session_id: int) -> None:
    with _get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))
        conn.commit()


# ── Message helpers ────────────────────────────────────────────────────────────


def get_messages(session_id: int) -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT role, content, timestamp FROM messages WHERE session_id=? ORDER BY id ASC",
            (session_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def add_message(session_id: int, role: str, content: str) -> None:
    ts = datetime.now().isoformat()
    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
            (session_id, role, content, ts),
        )
        conn.commit()


def clear_context(session_id: int) -> None:
    """Flush the message history for a session (context window wipe)."""
    with _get_conn() as conn:
        conn.execute("DELETE FROM messages WHERE session_id=?", (session_id,))
        conn.commit()


def replace_messages(session_id: int, messages: list[dict]) -> None:
    """Replace all messages in a session with a condensed set (post-summarise)."""
    with _get_conn() as conn:
        conn.execute("DELETE FROM messages WHERE session_id=?", (session_id,))
        ts = datetime.now().isoformat()
        conn.executemany(
            "INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
            [(session_id, m["role"], m["content"], ts) for m in messages],
        )
        conn.commit()
