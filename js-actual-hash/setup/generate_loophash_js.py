#!/usr/bin/env python3

import hashlib
from pathlib import Path


TEMPLATE = """const ROUND_CONSTANTS = [
{constants}
];
"""


def main() -> int:
    constants = []
    for index in range(64):
        constants.append(f'  "{hashlib.sha256(f"round_{index}".encode()).digest()[:16].hex()}"')
    output = TEMPLATE.format(constants=",\n".join(constants))
    target = Path(__file__).resolve().parent.parent / "src" / "server" / "static" / "loophash.constants.js"
    target.write_text(output, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
