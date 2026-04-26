"""SQLite для дедупликации заявок и хранения состояний."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_user_id    INTEGER NOT NULL,
    tg_username   TEXT,
    full_name     TEXT NOT NULL,
    phone         TEXT NOT NULL,
    inquiry       TEXT NOT NULL,
    crm_id        TEXT,
    crm_kind      TEXT,
    created_at    TEXT NOT NULL,
    delivered_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_leads_tg_user_id ON leads(tg_user_id);
CREATE INDEX IF NOT EXISTS idx_leads_phone ON leads(phone);
"""


def init_db(path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.executescript(SCHEMA)


@contextmanager
def connect(path: str) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def save_lead(
    db_path: str,
    *,
    tg_user_id: int,
    tg_username: str | None,
    full_name: str,
    phone: str,
    inquiry: str,
) -> int:
    now = datetime.now(timezone.utc).isoformat()
    with connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO leads (tg_user_id, tg_username, full_name, phone, inquiry, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (tg_user_id, tg_username, full_name, phone, inquiry, now),
        )
        return int(cur.lastrowid or 0)


def mark_delivered(db_path: str, lead_id: int, crm_id: str, crm_kind: str) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with connect(db_path) as conn:
        conn.execute(
            "UPDATE leads SET crm_id = ?, crm_kind = ?, delivered_at = ? WHERE id = ?",
            (crm_id, crm_kind, now, lead_id),
        )


def recent_lead_for_user(db_path: str, tg_user_id: int, within_seconds: int = 300) -> bool:
    """Дедуп: не дублируем заявку от одного юзера в течение 5 минут."""
    with connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT created_at FROM leads
            WHERE tg_user_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (tg_user_id,),
        ).fetchone()
    if not row:
        return False
    last = datetime.fromisoformat(row["created_at"])
    delta = (datetime.now(timezone.utc) - last).total_seconds()
    return delta < within_seconds
