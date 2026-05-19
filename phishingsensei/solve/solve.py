from __future__ import annotations

import json
import sys
from pathlib import Path

import requests


def load_config() -> dict:
    if len(sys.argv) > 1:
        config_path = Path(sys.argv[1])
    else:
        config_path = Path(__file__).with_name("config.json")
    return json.loads(config_path.read_text(encoding="utf-8"))


def main() -> int:
    config = load_config()

    html_text = Path(__file__).with_name("expected.html").read_text(encoding="utf-8")

    response = requests.post(
        f"{config['base_url'].rstrip('/')}/api/submit",
        json={"html": html_text},
        timeout=30,
    )
    payload = response.json()
    if not payload.get("success") or "flag" not in payload:
        raise SystemExit(json.dumps(payload, indent=2))
    print(payload["flag"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
