from __future__ import annotations

import shutil
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
GENERATED = ROOT / "generated"
RELEASE_DIR = GENERATED / "release"
PUBLIC_DIR = GENERATED / "public"


def copy_server_sources() -> None:
    source_root = ROOT / "src" / "server"
    for path in sorted(source_root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix not in {".go", ".mod", ".html"}:
            continue
        target = RELEASE_DIR / "src" / "server" / path.relative_to(source_root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def copy_public_assets() -> None:
    shutil.copytree(ROOT / "public", RELEASE_DIR / "public", dirs_exist_ok=True)
    shutil.copy2(ROOT / "release" / "README.md", RELEASE_DIR / "README.md")


def main() -> int:
    if GENERATED.exists():
        shutil.rmtree(GENERATED)
    RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)

    copy_server_sources()
    copy_public_assets()

    archive_path = PUBLIC_DIR / "src.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(RELEASE_DIR.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(RELEASE_DIR))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
