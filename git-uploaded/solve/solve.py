#!/usr/bin/env python3

import json
import re
import sys
import zlib
from pathlib import Path

import requests


HEX_SHA_RE = re.compile(r"[0-9a-f]{40}")
FLAG_RE = re.compile(r"FLAG\{[^}]+\}")


def fetch(base_url: str, path: str) -> bytes:
    response = requests.get(f"{base_url}/{path}", timeout=10)
    response.raise_for_status()
    return response.content


def load_object(base_url: str, sha: str) -> tuple[str, bytes]:
    compressed = fetch(base_url, f".git/objects/{sha[:2]}/{sha[2:]}")
    raw = zlib.decompress(compressed)
    header, payload = raw.split(b"\x00", 1)
    object_type = header.split(b" ", 1)[0].decode("ascii")
    return object_type, payload


def parse_tree(tree_payload: bytes) -> dict[str, str]:
    entries = {}
    offset = 0
    while offset < len(tree_payload):
        mode_end = tree_payload.index(b" ", offset)
        name_end = tree_payload.index(b"\x00", mode_end)
        name = tree_payload[mode_end + 1:name_end].decode("utf-8")
        sha = tree_payload[name_end + 1:name_end + 21].hex()
        entries[name] = sha
        offset = name_end + 21
    return entries


def main() -> int:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
    with config_path.open("r", encoding="utf-8") as handle:
        base_url = json.load(handle)["base_url"]

    try:
        head_ref = fetch(base_url, ".git/HEAD").decode("utf-8").strip()
        assert head_ref == "ref: refs/heads/master", "unexpected HEAD"

        development_ref = fetch(base_url, ".git/refs/heads/development").decode("utf-8").strip()
        assert HEX_SHA_RE.fullmatch(development_ref), "invalid development ref"

        object_type, commit_payload = load_object(base_url, development_ref)
        assert object_type == "commit", "development ref is not a commit"

        tree_sha = None
        for line in commit_payload.decode("utf-8").splitlines():
            if line.startswith("tree "):
                tree_sha = line.split(" ", 1)[1]
                break
        assert tree_sha and HEX_SHA_RE.fullmatch(tree_sha), "missing tree sha"

        object_type, tree_payload = load_object(base_url, tree_sha)
        assert object_type == "tree", "commit tree missing"

        tree_entries = parse_tree(tree_payload)
        flag_sha = tree_entries.get("flag.txt")
        assert flag_sha and HEX_SHA_RE.fullmatch(flag_sha), "flag.txt missing from development tree"

        object_type, blob_payload = load_object(base_url, flag_sha)
        assert object_type == "blob", "flag.txt is not a blob"

        flag = blob_payload.decode("utf-8").strip()
        assert FLAG_RE.fullmatch(flag), "invalid flag format"
    except (requests.RequestException, ValueError, AssertionError, zlib.error) as exc:
        print(exc, file=sys.stderr)
        return 1

    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
