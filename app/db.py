from collections.abc import Iterator
from contextlib import closing, contextmanager
import sqlite3

from app.config import database_path

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS members (
    group_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    position INTEGER NOT NULL,
    FOREIGN KEY (group_id) REFERENCES groups(id)
);
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL,
    payer TEXT NOT NULL,
    amount TEXT NOT NULL,
    description TEXT NOT NULL,
    FOREIGN KEY (group_id) REFERENCES groups(id)
);
CREATE TABLE IF NOT EXISTS expense_shares (
    expense_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    position INTEGER NOT NULL,
    FOREIGN KEY (expense_id) REFERENCES expenses(id)
);
"""


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with schema initialized and close it on exit."""
    with closing(sqlite3.connect(database_path())) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(_SCHEMA_SQL)
        with conn:
            yield conn


def insert_group(name: str, participants: list[str]) -> int:
    """Insert a group and its ordered participants, returning the new group ID."""
    with get_conn() as conn:
        cursor = conn.execute("INSERT INTO groups (name) VALUES (?)", (name,))
        group_id = int(cursor.lastrowid)
        conn.executemany(
            "INSERT INTO members (group_id, name, position) VALUES (?, ?, ?)",
            [(group_id, person, idx) for idx, person in enumerate(participants)],
        )
        return group_id


def get_group(group_id: int) -> dict | None:
    """Fetch a group and its ordered participants by ID, or None if missing."""
    with get_conn() as conn:
        row = conn.execute("SELECT id, name FROM groups WHERE id = ?", (group_id,)).fetchone()
        if row is None:
            return None
        members = conn.execute(
            "SELECT name FROM members WHERE group_id = ? ORDER BY position",
            (group_id,),
        ).fetchall()
        return {
            "id": row["id"],
            "name": row["name"],
            "participants": [item["name"] for item in members],
        }


def insert_expense(
    group_id: int,
    payer: str,
    amount: str,
    description: str,
    participants: list[str],
) -> int:
    """Insert an expense and its ordered participant shares, returning the expense ID."""
    with get_conn() as conn:
        cursor = conn.execute(
            "INSERT INTO expenses (group_id, payer, amount, description) VALUES (?, ?, ?, ?)",
            (group_id, payer, amount, description),
        )
        expense_id = int(cursor.lastrowid)
        conn.executemany(
            "INSERT INTO expense_shares (expense_id, name, position) VALUES (?, ?, ?)",
            [(expense_id, person, idx) for idx, person in enumerate(participants)],
        )
        return expense_id


def list_expenses(group_id: int) -> list[dict]:
    """Return all expenses for a group ordered by ID, each with ordered participants."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, payer, amount, description FROM expenses WHERE group_id = ? ORDER BY id",
            (group_id,),
        ).fetchall()
        expenses = []
        for row in rows:
            shares = conn.execute(
                "SELECT name FROM expense_shares WHERE expense_id = ? ORDER BY position",
                (row["id"],),
            ).fetchall()
            expenses.append(
                {
                    "id": row["id"],
                    "payer": row["payer"],
                    "amount": row["amount"],
                    "description": row["description"],
                    "participants": [share["name"] for share in shares],
                }
            )
        return expenses
