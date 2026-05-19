#!/usr/bin/env python3

import io
import json
import re
import sys
import zipfile
from pathlib import Path

import requests


FLAG_RE = re.compile(r"FLAG\{[^}]+\}")


def main() -> int:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
    with config_path.open("r", encoding="utf-8") as handle:
        base_url = json.load(handle)["base_url"]

    try:
        response = requests.get(f"{base_url}/accounting_flagged.xlsx", timeout=10)
        response.raise_for_status()

        with zipfile.ZipFile(io.BytesIO(response.content)) as workbook:
            assert "flag.txt" in workbook.namelist(), "flag.txt missing from workbook"
            flag = workbook.read("flag.txt").decode("utf-8").strip()
        assert FLAG_RE.fullmatch(flag), "invalid flag format"
    except (requests.RequestException, zipfile.BadZipFile, AssertionError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1

    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
