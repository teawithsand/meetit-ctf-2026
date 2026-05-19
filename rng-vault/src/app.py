from __future__ import annotations

import json
import os
from functools import wraps
from io import BytesIO

from flask import Flask, abort, flash, redirect, render_template, request, send_file, session, url_for

from crypto import decrypt_payload, load_or_create_key
from db import count_entries, fetch_audit_events, fetch_audit_events_for_username, fetch_entry_for_owner_id_slug, fetch_entry_for_owner_slug, fetch_user_by_id, list_entries_for_owner
from services import EntryConflict, UsernameReserved, UsernameTaken, authenticate_user, create_vault_entry, record_event, register_member


DB_PATH = os.environ.get("DB_PATH", "/app/data/vault.db")
SESSION_SECRET_PATH = os.environ.get("SESSION_SECRET_PATH") or os.environ.get("SECRET_KEY_PATH")

app = Flask(__name__)


def configure_session_secret() -> None:
    app.config["SECRET_KEY"] = load_or_create_key(SESSION_SECRET_PATH)


def initialize_runtime() -> None:
    configure_session_secret()
    record_event(DB_PATH, None, "runtime_ready", "Portico Keysafe accepted connections")


initialize_runtime()


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return fetch_user_by_id(DB_PATH, int(user_id))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = current_user()
        if user is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


@app.get("/")
def index():
    if current_user() is not None:
        return redirect(url_for("vault"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        errors = []
        if len(username) < 3 or not username.replace("-", "").replace("_", "").isalnum():
            errors.append("Choose a username with at least three letters or numbers.")
        if len(password) < 10:
            errors.append("Choose a password with at least ten characters.")
        if not errors:
            try:
                user_id = register_member(DB_PATH, username, password)
            except UsernameReserved:
                errors.append("This username is reserved for internal users.")
            except UsernameTaken:
                errors.append("That username is already in use.")
            else:
                record_event(DB_PATH, user_id, "register", "account created")
                session["user_id"] = user_id
                flash("Your account is ready.")
                return redirect(url_for("vault"))
        for message in errors:
            flash(message, "error")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = authenticate_user(DB_PATH, username, password)
        if user is None:
            record_event(DB_PATH, None, "login_failed", f"username={username}")
            flash("We could not sign you in with those credentials.", "error")
        else:
            session["user_id"] = int(user["id"])
            record_event(DB_PATH, int(user["id"]), "login", "session started")
            return redirect(url_for("vault"))
    return render_template("login.html")


@app.post("/logout")
@login_required
def logout():
    user = current_user()
    if user is not None:
        record_event(DB_PATH, int(user["id"]), "logout", "session ended")
    session.clear()
    return redirect(url_for("login"))


@app.route("/vault", methods=["GET", "POST"])
@login_required
def vault():
    user = current_user()
    if user is None:
        return redirect(url_for("login"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        content = request.form.get("content", "")
        if not name:
            flash("Add a file name before saving.", "error")
        elif not content.strip():
            flash("Add file contents before saving.", "error")
        else:
            try:
                slug = create_vault_entry(DB_PATH, int(user["id"]), name, content)
            except EntryConflict:
                flash("Choose a different file name for this workspace.", "error")
            else:
                record_event(DB_PATH, int(user["id"]), "entry_created", f"name={name};slug={slug}")
                flash("Saved to your workspace.")
                return redirect(url_for("vault"))
    entries = list_entries_for_owner(DB_PATH, int(user["id"]))
    audit_events = fetch_audit_events(DB_PATH, int(user["id"]))
    return render_template(
        "vault.html",
        current_user=user,
        entries=entries,
        audit_events=audit_events,
        entry_count=count_entries(DB_PATH, int(user["id"])),
    )


@app.get("/items/<slug>")
@login_required
def item_detail(slug: str):
    user = current_user()
    if user is None:
        return redirect(url_for("login"))
    entry = fetch_entry_for_owner_id_slug(DB_PATH, int(user["id"]), slug.strip())
    if entry is None:
        abort(404)
    plaintext = decrypt_payload(entry["ciphertext"])
    record_event(DB_PATH, int(user["id"]), "item_viewed", f"slug={entry['slug']}")
    return render_template("item.html", current_user=user, entry=entry, plaintext=plaintext)


@app.get("/download/<owner>/<slug>")
@login_required
def download(owner: str, slug: str):
    user = current_user()
    if user is None:
        return redirect(url_for("login"))
    entry = fetch_entry_for_owner_slug(DB_PATH, owner.strip().lower(), slug.strip())
    record_event(DB_PATH, int(user["id"]), "download", f"owner={owner.strip().lower()},slug={slug.strip()}")
    if entry is None:
        abort(404)
    payload = {
        "owner": entry["owner_username"],
        "name": entry["name"],
        "created_at": entry["created_at"],
        "payload": entry["ciphertext"],
    }
    filename = f"{entry['slug']}.vault"
    return send_file(
        BytesIO(json.dumps(payload).encode("utf-8")),
        mimetype="application/json",
        as_attachment=True,
        download_name=filename,
    )


@app.get("/activity/<username>")
@login_required
def activity(username: str):
    user = current_user()
    if user is None:
        return redirect(url_for("login"))
    events = fetch_audit_events_for_username(DB_PATH, username.strip().lower())
    record_event(DB_PATH, int(user["id"]), "activity_view", f"username={username.strip().lower()}")
    payload = [
        {"event": event["event"], "details": event["details"], "created_at": event["created_at"]}
        for event in events
    ]
    return app.response_class(json.dumps(payload), mimetype="application/json")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

