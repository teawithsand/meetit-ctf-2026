from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

from db import fetch_user_by_username, initialize_database
from services import EntryConflict, UsernameTaken, create_account, create_vault_entry, record_event


DB_PATH = os.environ.get("DB_PATH", "/app/data/vault.db")
SECRET_KEY_PATH = os.environ.get("SECRET_KEY_PATH")


def ensure_account(
    db_path: str,
    username: str,
    password: str,
    role: str = "member",
    *,
    allow_reserved: bool = False,
) -> int:
    existing = fetch_user_by_username(db_path, username.strip().lower())
    if existing is not None:
        return int(existing["id"])
    try:
        return create_account(db_path, username, password, role, allow_reserved=allow_reserved)
    except UsernameTaken:
        existing = fetch_user_by_username(db_path, username.strip().lower())
        if existing is None:
            raise
        return int(existing["id"])


def find_user_id(db_path: str, username: str) -> int:
    existing = fetch_user_by_username(db_path, username.strip().lower())
    if existing is None:
        raise ValueError(f"unknown user: {username}")
    return int(existing["id"])


def create_item(db_path: str, username: str, name: str, content: str, secret_path: str | None = None) -> str:
    owner_id = find_user_id(db_path, username)
    return create_vault_entry(db_path, owner_id, name, content, secret_path)


def append_event(db_path: str, username: str, event: str, details: str) -> None:
    record_event(db_path, find_user_id(db_path, username), event, details)


def seed_demo_state(db_path: str, admin_password: str, flag: str, started_at: str, secret_path: str | None) -> None:
    admin_id = ensure_account(db_path, "admin", admin_password, "admin", allow_reserved=True)
    analyst_id = ensure_account(db_path, "sophie", "WelcomePortico1", "member")

    admin_name = "Partner VPN approvals"
    try:
        admin_slug = create_vault_entry(db_path, admin_id, admin_name, flag, secret_path)
    except EntryConflict:
        admin_slug = "partner-vpn-approvals"

    admin_events = [
        ("service_started", f"Portico Keysafe started at {started_at}"),
        ("login", "session started from dashboard"),
        ("search_performed", "query=vpn"),
        ("item_created", f"name={admin_name};slug={admin_slug}"),
        ("item_viewed", f"slug={admin_slug}"),
    ]
    for event, details in admin_events:
        record_event(db_path, admin_id, event, details)

    sample_entries = [
        ("Shared vendor access", "Rotate the shared vendor access code before Friday."),
        ("Quarterly billing notes", "Remember to verify the April invoice totals before approval."),
    ]
    for name, content in sample_entries:
        try:
            slug = create_vault_entry(db_path, analyst_id, name, content, secret_path)
        except EntryConflict:
            continue
        record_event(db_path, analyst_id, "item_created", f"name={name};slug={slug}")
    record_event(db_path, analyst_id, "login", "session started from dashboard")


def serve() -> None:
    os.execvp("gunicorn", ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage the Portico Keysafe application state.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init-db")

    create_user = subparsers.add_parser("create-user")
    create_user.add_argument("username")
    create_user.add_argument("password")
    create_user.add_argument("--role", default="member")
    create_user.add_argument("--allow-reserved", action="store_true")

    create_entry = subparsers.add_parser("create-item")
    create_entry.add_argument("username")
    create_entry.add_argument("name")
    create_entry.add_argument("content")

    record = subparsers.add_parser("record-event")
    record.add_argument("username")
    record.add_argument("event")
    record.add_argument("details")

    subparsers.add_parser("seed-demo-state")
    subparsers.add_parser("serve")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "init-db":
        initialize_database(DB_PATH)
        return 0
    if args.command == "create-user":
        ensure_account(DB_PATH, args.username, args.password, args.role, allow_reserved=args.allow_reserved)
        return 0
    if args.command == "create-item":
        create_item(DB_PATH, args.username, args.name, args.content, SECRET_KEY_PATH)
        return 0
    if args.command == "record-event":
        append_event(DB_PATH, args.username, args.event, args.details)
        return 0
    if args.command == "seed-demo-state":
        seed_demo_state(
            DB_PATH,
            os.environ["ADMIN_PASSWORD"],
            os.environ["FLAG"],
            os.environ["STARTED_AT_GMT"],
            SECRET_KEY_PATH,
        )
        return 0
    if args.command == "serve":
        serve()
        return 0
    parser.error(f"unknown command: {args.command}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
