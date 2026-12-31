import json
import sqlite3
import uuid
from pathlib import Path

DB_PATH = Path("data/traces.db")


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS traces (
        trace_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        question TEXT NOT NULL, answer TEXT NOT NULL, can_answer INTEGER NOT NULL, gate TEXT,
        prompt_id TEXT, variant TEXT, total_ms INTEGER, trace_json TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS feedback (
        trace_id TEXT PRIMARY KEY REFERENCES traces(trace_id), rating INTEGER NOT NULL CHECK (rating IN (-1, 1)),
        comment TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    return conn


def save_trace(tenant_id: str, question: str, answer: str, can_answer: bool, variant: str, trace: dict) -> str:
    trace_id = str(uuid.uuid4())
    with _conn() as conn:
        conn.execute(
            "INSERT INTO traces (trace_id, tenant_id, question, answer, can_answer, gate, prompt_id, variant,"
            " total_ms, trace_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (trace_id, tenant_id, question, answer, int(can_answer), trace.get("gate"), trace.get("prompt_id"),
             variant, trace.get("total_ms"), json.dumps(trace, ensure_ascii=False)))
    return trace_id


def add_feedback(trace_id: str, tenant_id: str, rating: int, comment: str | None) -> bool:
    """Returns False if the trace doesn't exist FOR THIS TENANT. Tenant isolation applies to feedback too:
    acme must not be able to rate (or probe for) globex's traces. Re-rating overwrites the old rating."""
    with _conn() as conn:
        owner = conn.execute("SELECT tenant_id FROM traces WHERE trace_id = ?", (trace_id,)).fetchone()
        if owner is None or owner[0] != tenant_id:
            return False
        conn.execute("INSERT INTO feedback (trace_id, rating, comment) VALUES (?, ?, ?) "
                     "ON CONFLICT(trace_id) DO UPDATE SET rating = excluded.rating, comment = excluded.comment",
                     (trace_id, rating, comment))
    return True


def traces_with_feedback() -> list[dict]:
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""SELECT t.*, f.rating, f.comment FROM traces t
                               LEFT JOIN feedback f ON f.trace_id = t.trace_id ORDER BY t.created_at""").fetchall()
    return [dict(r) for r in rows]
