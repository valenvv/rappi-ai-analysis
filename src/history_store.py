"""
history_store.py
Persistencia en SQLite para historial de chats y reportes.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Iterable

DB_PATH = Path("data") / "history.db"
ASSETS_DIR = Path("data") / "chat_assets"


def _get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_sessions (
                session_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                dataframe_csv_path TEXT,
                figure_json_path TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(session_id) REFERENCES chat_sessions(session_id)
            )
            """
        )
        _ensure_chat_columns(conn)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                report_id TEXT PRIMARY KEY,
                summary TEXT NOT NULL,
                html TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def save_chat_session(session_id: str, title: str) -> None:
    created_at = datetime.now().isoformat(timespec="seconds")
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO chat_sessions(session_id, title, created_at)
            VALUES (?, ?, ?)
            """,
            (session_id, title, created_at),
        )


def _ensure_chat_columns(conn: sqlite3.Connection) -> None:
    existing = {
        row["name"] for row in conn.execute("PRAGMA table_info(chat_messages)").fetchall()
    }
    if "dataframe_csv_path" not in existing:
        conn.execute("ALTER TABLE chat_messages ADD COLUMN dataframe_csv_path TEXT")
    if "figure_json_path" not in existing:
        conn.execute("ALTER TABLE chat_messages ADD COLUMN figure_json_path TEXT")


def save_chat_message(
    session_id: str,
    role: str,
    content: str,
    dataframe_csv_path: str | None = None,
    figure_json_path: str | None = None,
) -> None:
    created_at = datetime.now().isoformat(timespec="seconds")
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO chat_messages(session_id, role, content, dataframe_csv_path, figure_json_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, role, content, dataframe_csv_path, figure_json_path, created_at),
        )


def list_chat_sessions(limit: int = 10) -> list[sqlite3.Row]:
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT session_id, title, created_at
            FROM chat_sessions
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return list(rows)


def load_chat_messages(session_id: str) -> list[sqlite3.Row]:
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT role, content, dataframe_csv_path, figure_json_path, created_at
            FROM chat_messages
            WHERE session_id = ?
            ORDER BY id ASC
            """,
            (session_id,),
        ).fetchall()
    return list(rows)


def get_assets_dir(session_id: str) -> Path:
    path = ASSETS_DIR / session_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def delete_chat_session(session_id: str) -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            DELETE FROM chat_messages WHERE session_id = ?
            """,
            (session_id,),
        )
        conn.execute(
            """
            DELETE FROM chat_sessions WHERE session_id = ?
            """,
            (session_id,),
        )

    assets_path = ASSETS_DIR / session_id
    if assets_path.exists():
        for child in assets_path.glob("*"):
            child.unlink(missing_ok=True)
        assets_path.rmdir()


def save_report(report_id: str, summary: str, html: str) -> None:
    created_at = datetime.now().isoformat(timespec="seconds")
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO reports(report_id, summary, html, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (report_id, summary, html, created_at),
        )


def list_reports(limit: int = 10) -> list[sqlite3.Row]:
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT report_id, summary, created_at
            FROM reports
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return list(rows)


def get_report(report_id: str) -> sqlite3.Row | None:
    with _get_conn() as conn:
        row = conn.execute(
            """
            SELECT report_id, summary, html, created_at
            FROM reports
            WHERE report_id = ?
            """,
            (report_id,),
        ).fetchone()
    return row
