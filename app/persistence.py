from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Optional

from app.config import get_config
from app.models import Message, Plan, PlanStep


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(get_config().db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                compressed_summary TEXT,
                user_preferences TEXT DEFAULT '{}',
                current_plan_id TEXT,
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            );

            CREATE TABLE IF NOT EXISTS plans (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                title TEXT NOT NULL,
                steps TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            );
        """)


# ---- Conversation CRUD ----

def upsert_conversation(
    conversation_id: str,
    compressed_summary: Optional[str] = None,
    user_preferences: Optional[dict] = None,
    current_plan_id: Optional[str] = None,
) -> None:
    now = datetime.utcnow().isoformat()
    with _connect() as conn:
        existing = conn.execute(
            "SELECT id FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        if existing:
            conn.execute(
                """UPDATE conversations
                   SET compressed_summary=?, user_preferences=?, current_plan_id=?, updated_at=?
                   WHERE id=?""",
                (
                    compressed_summary,
                    json.dumps(user_preferences or {}),
                    current_plan_id,
                    now,
                    conversation_id,
                ),
            )
        else:
            conn.execute(
                """INSERT INTO conversations (id, compressed_summary, user_preferences, current_plan_id, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    conversation_id,
                    compressed_summary,
                    json.dumps(user_preferences or {}),
                    current_plan_id,
                    now,
                    now,
                ),
            )


def load_conversation_meta(conversation_id: str) -> Optional[dict]:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        if not row:
            return None
        return dict(row)


def list_conversations() -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, current_plan_id, created_at, updated_at FROM conversations ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


# ---- Message CRUD ----

def save_message(conversation_id: str, msg: Message) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO messages (id, conversation_id, role, content, timestamp) VALUES (?, ?, ?, ?, ?)",
            (msg.id, conversation_id, msg.role, msg.content, msg.timestamp.isoformat()),
        )


def load_messages(conversation_id: str) -> list[Message]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY timestamp ASC",
            (conversation_id,),
        ).fetchall()
        return [
            Message(
                id=r["id"],
                role=r["role"],
                content=r["content"],
                timestamp=datetime.fromisoformat(r["timestamp"]),
            )
            for r in rows
        ]


# ---- Plan CRUD ----

def save_plan(plan: Plan) -> None:
    with _connect() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO plans (id, conversation_id, version, title, steps, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                plan.id,
                plan.conversation_id,
                plan.version,
                plan.title,
                json.dumps([s.model_dump() for s in plan.steps]),
                plan.created_at.isoformat(),
                plan.updated_at.isoformat(),
            ),
        )


def load_plan(plan_id: str) -> Optional[Plan]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM plans WHERE id = ?", (plan_id,)).fetchone()
        if not row:
            return None
        return _row_to_plan(row)


def load_latest_plan(conversation_id: str) -> Optional[Plan]:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM plans WHERE conversation_id = ? ORDER BY version DESC LIMIT 1",
            (conversation_id,),
        ).fetchone()
        if not row:
            return None
        return _row_to_plan(row)


def load_plan_versions(conversation_id: str) -> list[Plan]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM plans WHERE conversation_id = ? ORDER BY version ASC",
            (conversation_id,),
        ).fetchall()
        return [_row_to_plan(r) for r in rows]


def _row_to_plan(row: sqlite3.Row) -> Plan:
    steps = [PlanStep(**s) for s in json.loads(row["steps"])]
    return Plan(
        id=row["id"],
        conversation_id=row["conversation_id"],
        version=row["version"],
        title=row["title"],
        steps=steps,
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(row["updated_at"]),
    )
