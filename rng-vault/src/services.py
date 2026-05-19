from __future__ import annotations

import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from crypto import encrypt_text
from db import fetch_user_by_username, insert_audit_event, insert_entry, insert_user


class ServiceError(Exception):
    pass


class UsernameTaken(ServiceError):
    pass


class UsernameReserved(ServiceError):
    pass


class EntryConflict(ServiceError):
    pass


RESERVED_USERNAMES = {"admin"}


def slugify(value: str) -> str:
    lowered = value.lower().strip()
    pieces = []
    current = []
    for char in lowered:
        if char.isalnum():
            current.append(char)
        elif current:
            pieces.append("".join(current))
            current = []
    if current:
        pieces.append("".join(current))
    return "-".join(pieces) or "entry"


def normalize_username(value: str) -> str:
    return value.strip().lower()


def record_event(db_path: str, user_id: int | None, event: str, details: str) -> None:
    insert_audit_event(db_path, user_id, event, details)


def create_account(
    db_path: str,
    username: str,
    password: str,
    role: str = "member",
    *,
    allow_reserved: bool = False,
) -> int:
    normalized = normalize_username(username)
    if not allow_reserved and normalized in RESERVED_USERNAMES:
        raise UsernameReserved(normalized)
    if fetch_user_by_username(db_path, normalized) is not None:
        raise UsernameTaken(normalized)
    try:
        return insert_user(db_path, normalized, generate_password_hash(password), role)
    except sqlite3.IntegrityError as exc:
        raise UsernameTaken(normalized) from exc


def register_member(db_path: str, username: str, password: str) -> int:
    return create_account(db_path, username, password, "member")


def authenticate_user(db_path: str, username: str, password: str):
    normalized = normalize_username(username)
    user = fetch_user_by_username(db_path, normalized)
    if user is None or not check_password_hash(user["password_hash"], password):
        return None
    return user


def create_vault_entry(
    db_path: str,
    owner_id: int,
    name: str,
    content: str,
    secret_path: str | None = None,
) -> str:
    slug = slugify(name)
    ciphertext = encrypt_text(content, secret_path)
    try:
        insert_entry(db_path, owner_id, name, slug, ciphertext)
    except sqlite3.IntegrityError as exc:
        raise EntryConflict(slug) from exc
    return slug
