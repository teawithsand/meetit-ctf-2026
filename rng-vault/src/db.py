from __future__ import annotations

import sqlite3
from typing import Any

from werkzeug.security import generate_password_hash


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'member',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS vault_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    slug TEXT NOT NULL,
    ciphertext TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users (id),
    UNIQUE (owner_id, slug)
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    event TEXT NOT NULL,
    details TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id)
);
"""


def connect(db_path: str) -> sqlite3.Connection:
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(db_path: str) -> None:
    with connect(db_path) as connection:
        connection.executescript(SCHEMA)
        connection.commit()


def fetch_user_by_username(db_path: str, username: str) -> sqlite3.Row | None:
    with connect(db_path) as connection:
        return connection.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,),
        ).fetchone()


def fetch_user_by_id(db_path: str, user_id: int) -> sqlite3.Row | None:
    with connect(db_path) as connection:
        return connection.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()


def insert_user(db_path: str, username: str, password_hash: str, role: str) -> int:
    with connect(db_path) as connection:
        cursor = connection.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, password_hash, role),
        )
        connection.commit()
        return int(cursor.lastrowid)


def create_user(db_path: str, username: str, password: str) -> int:
    password_hash = generate_password_hash(password)
    return insert_user(db_path, username, password_hash, "member")


def insert_entry(db_path: str, owner_id: int, name: str, slug: str, ciphertext: str) -> int:
    with connect(db_path) as connection:
        cursor = connection.execute(
            "INSERT INTO vault_entries (owner_id, name, slug, ciphertext) VALUES (?, ?, ?, ?)",
            (owner_id, name, slug, ciphertext),
        )
        connection.commit()
        return int(cursor.lastrowid)


def create_entry(db_path: str, owner_id: int, name: str, slug: str, ciphertext: str) -> int:
    return insert_entry(db_path, owner_id, name, slug, ciphertext)


def list_entries_for_owner(db_path: str, owner_id: int) -> list[sqlite3.Row]:
    with connect(db_path) as connection:
        return connection.execute(
            "SELECT id, name, slug, created_at FROM vault_entries WHERE owner_id = ? ORDER BY created_at DESC, id DESC",
            (owner_id,),
        ).fetchall()


def fetch_entry_for_owner_slug(db_path: str, owner_username: str, slug: str) -> sqlite3.Row | None:
    with connect(db_path) as connection:
        return connection.execute(
            """
            SELECT vault_entries.id, vault_entries.name, vault_entries.slug, vault_entries.ciphertext, vault_entries.created_at, users.username AS owner_username
            FROM vault_entries
            JOIN users ON users.id = vault_entries.owner_id
            WHERE users.username = ? AND vault_entries.slug = ?
            """,
            (owner_username, slug),
        ).fetchone()


def fetch_entry_for_owner_id_slug(db_path: str, owner_id: int, slug: str) -> sqlite3.Row | None:
    with connect(db_path) as connection:
        return connection.execute(
            """
            SELECT vault_entries.id, vault_entries.name, vault_entries.slug, vault_entries.ciphertext, vault_entries.created_at
            FROM vault_entries
            WHERE vault_entries.owner_id = ? AND vault_entries.slug = ?
            """,
            (owner_id, slug),
        ).fetchone()


def insert_audit_event(db_path: str, user_id: int | None, event: str, details: str) -> None:
    with connect(db_path) as connection:
        connection.execute(
            "INSERT INTO audit_log (user_id, event, details) VALUES (?, ?, ?)",
            (user_id, event, details),
        )
        connection.commit()


def log_event(db_path: str, user_id: int | None, event: str, details: str) -> None:
    insert_audit_event(db_path, user_id, event, details)


def username_exists(db_path: str, username: str) -> bool:
    return fetch_user_by_username(db_path, username) is not None


def count_entries(db_path: str, owner_id: int) -> int:
    with connect(db_path) as connection:
        row = connection.execute(
            "SELECT COUNT(*) AS entry_count FROM vault_entries WHERE owner_id = ?",
            (owner_id,),
        ).fetchone()
        return int(row["entry_count"])


def fetch_audit_events(db_path: str, owner_id: int) -> list[sqlite3.Row]:
    with connect(db_path) as connection:
        return connection.execute(
            "SELECT event, details, created_at FROM audit_log WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 5",
            (owner_id,),
        ).fetchall()


def fetch_audit_events_for_username(db_path: str, username: str) -> list[sqlite3.Row]:
    with connect(db_path) as connection:
        return connection.execute(
            """
            SELECT audit_log.event, audit_log.details, audit_log.created_at
            FROM audit_log
            JOIN users ON users.id = audit_log.user_id
            WHERE users.username = ?
            ORDER BY audit_log.created_at DESC, audit_log.id DESC
            LIMIT 10
            """,
            (username,),
        ).fetchall()
