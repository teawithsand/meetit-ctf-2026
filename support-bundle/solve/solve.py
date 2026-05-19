#!/usr/bin/env python3

import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

import requests


FLAG_RE = re.compile(r"FLAG\{[^}]+\}")
PART_RE = re.compile(r"rollout token \[(\d)/2\]: (.+)")
TARGET_NAME = "docs/release-notes.txt"


def extract_fragment(payload: str) -> tuple[int, str]:
    match = PART_RE.search(payload)
    if not match:
        raise ValueError("rollout token missing")
    return int(match.group(1)), match.group(2).strip()


def read_first_duplicate_with_go(archive_path: Path) -> str:
    go_source = '''package main

import (
    "archive/zip"
    "fmt"
    "io"
    "os"
)

func main() {
    if len(os.Args) != 2 {
        panic("usage: probe <zip>")
    }
    r, err := zip.OpenReader(os.Args[1])
    if err != nil { panic(err) }
    defer r.Close()
    f, err := r.Open("docs/release-notes.txt")
    if err != nil { panic(err) }
    defer f.Close()
    data, err := io.ReadAll(f)
    if err != nil { panic(err) }
    fmt.Print(string(data))
}
'''
    with tempfile.TemporaryDirectory() as temp_dir:
        source_path = Path(temp_dir) / "probe.go"
        source_path.write_text(go_source, encoding="utf-8")
        result = subprocess.run(
            ["go", "run", str(source_path), str(archive_path)],
            check=True,
            capture_output=True,
            text=True,
        )
    return result.stdout


def main() -> int:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
    with config_path.open("r", encoding="utf-8") as handle:
        base_url = json.load(handle)["base_url"]

    try:
        response = requests.get(f"{base_url}/support-bundle-2026.4.zip", timeout=10)
        response.raise_for_status()

        parts: dict[int, str] = {}
        with tempfile.NamedTemporaryFile(suffix=".zip") as temp_zip:
            temp_zip.write(response.content)
            temp_zip.flush()
            sequence, fragment = extract_fragment(read_first_duplicate_with_go(Path(temp_zip.name)))
            parts[sequence] = fragment

        with ZipFile(io.BytesIO(response.content)) as archive:
            infos = archive.infolist()
            duplicate_infos = [info for info in infos if info.filename == TARGET_NAME]
            assert len(duplicate_infos) == 2, "expected duplicate release notes entries"
            sequence, fragment = extract_fragment(archive.read(TARGET_NAME).decode("utf-8"))
            parts[sequence] = fragment
            first_info = duplicate_infos[0]
            sequence, fragment = extract_fragment(archive.read(first_info).decode("utf-8"))
            assert sequence == 1, "first duplicate entry drifted"
            assert fragment == parts[sequence], "python and go disagreed on first duplicate content"

        assert sorted(parts) == [1, 2], "missing rollout token fragment"
        flag = "".join(parts[index] for index in [1, 2])
        assert FLAG_RE.fullmatch(flag), "invalid flag format"
    except (requests.RequestException, ValueError, AssertionError, FileNotFoundError, subprocess.CalledProcessError) as exc:
        print(exc, file=sys.stderr)
        return 1

    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
