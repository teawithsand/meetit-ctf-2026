import os
from pathlib import Path
from zipfile import ZipFile


TARGET_NAME = "docs/release-notes.txt"
OUTPUT_NAME = "support-bundle-2026.4.zip"


def split_flag(flag: str) -> tuple[str, str]:
    cut = len(flag) // 2
    return flag[:cut], flag[cut:]


def make_payload(title: str, sequence: int, fragment: str) -> bytes:
    return (
        f"{title}\n"
        f"rollout token [{sequence}/2]: {fragment}\n"
        "status: retained for importer compatibility\n"
    ).encode("utf-8")


def main() -> None:
    flag = os.environ["FLAG"]
    parts = split_flag(flag)
    output_root = Path("/build") if Path("/build").is_dir() else Path(__file__).resolve().parent

    manifest = (
        '{\n'
        '  "bundle": "support-bundle-2026.4",\n'
        '  "notes_path": "docs/release-notes.txt",\n'
        '  "note": "legacy consumers may prefer the archived notes entry"\n'
        '}\n'
    ).encode("utf-8")
    archived = make_payload("Archived rollout notes", 1, parts[0])
    current = make_payload("Current rollout notes", 2, parts[1])

    output_path = output_root / OUTPUT_NAME
    with ZipFile(output_path, "w") as archive:
        archive.writestr("bundle-manifest.json", manifest)
        archive.writestr(TARGET_NAME, archived)
        archive.writestr(TARGET_NAME, current)

    with ZipFile(output_path) as archive:
        infos = archive.infolist()
        duplicate_infos = [info for info in infos if info.filename == TARGET_NAME]
        assert len(duplicate_infos) == 2
        assert archive.read(TARGET_NAME).decode("utf-8").find(parts[1]) != -1
        assert archive.read(duplicate_infos[0]).decode("utf-8").find(parts[0]) != -1
        assert archive.namelist().count(TARGET_NAME) == 2


if __name__ == "__main__":
    main()
