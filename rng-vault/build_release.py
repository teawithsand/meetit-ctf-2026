from __future__ import annotations

import os
import random
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from crypto import load_or_create_key
from db import initialize_database


ROOT = Path(__file__).resolve().parent
GENERATED = ROOT / "generated"
DATA_DIR = GENERATED / "data"
PUBLIC_DIR = GENERATED / "public"
RELEASE_DIR = GENERATED / "release"
SRC_DIR = ROOT / "src"
SOURCE_ARCHIVE_NAME = os.environ.get("SOURCE_ARCHIVE_NAME", "src.zip")
BUILD_SECRET_KEY_PATH = str(DATA_DIR / ".build-vault-key")
TIME_FORMAT = "%Y-%m-%d %H:%M:%S GMT"


def parse_started_at(value: str) -> int:
    moment = datetime.strptime(value, TIME_FORMAT)
    return int(moment.replace(tzinfo=timezone.utc).timestamp())


def build_release_tree() -> None:
    if RELEASE_DIR.exists():
        shutil.rmtree(RELEASE_DIR)
    (RELEASE_DIR / "src").mkdir(parents=True, exist_ok=True)
    shutil.copytree(SRC_DIR, RELEASE_DIR / "src", dirs_exist_ok=True)


def create_source_zip() -> None:
    zip_path = PUBLIC_DIR / SOURCE_ARCHIVE_NAME
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(RELEASE_DIR.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(RELEASE_DIR))


def main() -> int:
    started_at = os.environ["STARTED_AT_GMT"]
    seed_value = parse_started_at(started_at)
    if GENERATED.exists():
        shutil.rmtree(GENERATED)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    random.seed(seed_value)
    load_or_create_key(BUILD_SECRET_KEY_PATH)
    initialize_database(str(DATA_DIR / "vault.db"))
    build_release_tree()
    create_source_zip()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
