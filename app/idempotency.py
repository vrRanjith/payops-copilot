import hashlib
import json
import sqlite3
from pathlib import Path

DB_PATH = Path("data/idempotency.db")


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS idempotency (
        key TEXT PRIMARY KEY, request_hash TEXT NOT NULL, status TEXT NOT NULL,
        response_json TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    return conn


def request_hash(body: dict) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


class IdempotencyConflict(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code, self.detail = status_code, detail


def begin(key: str, req_hash: str) -> dict | None:
    """Returns a stored response to replay, or None if the caller should process the request."""
    with _conn() as conn:
        row = conn.execute("SELECT request_hash, status, response_json FROM idempotency WHERE key=?", (key,)).fetchone()
        if row:
            stored_hash, status, response_json = row
            if stored_hash != req_hash:
                raise IdempotencyConflict(422, "Idempotency-Key reused with a different request body")
            if status == "in_progress":
                raise IdempotencyConflict(409, "A request with this Idempotency-Key is still in progress")
            return json.loads(response_json)
        try:
            conn.execute("INSERT INTO idempotency (key, request_hash, status) VALUES (?, ?, 'in_progress')", (key, req_hash))
        except sqlite3.IntegrityError:  # lost a race with a concurrent duplicate
            raise IdempotencyConflict(409, "Concurrent request with the same Idempotency-Key")
    return None


def complete(key: str, response: dict) -> None:
    with _conn() as conn:
        conn.execute("UPDATE idempotency SET status='completed', response_json=? WHERE key=?", (json.dumps(response), key))


def abandon(key: str) -> None:
    with _conn() as conn:
        conn.execute("DELETE FROM idempotency WHERE key=?", (key,))
