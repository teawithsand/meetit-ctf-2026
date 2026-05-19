#!/usr/bin/env python3

import json
import re
import socket
import sys
import time
import unicodedata
from pathlib import Path


FLAG_RE = re.compile(r"FLAG\{[^}]+\}")
FRAGMENT_RE = re.compile(
    r'source=collector\b.*?worker=flush-09\b.*?lane=ledger\b.*?path=/flag\b.*?part=(\d{2})/(\d{2})\b.*?gate=([0-9a-f]{2})\b.*?chunk="([^"]+)"\s+status=commit',
    re.DOTALL,
)
OSC_7BIT_RE = re.compile(br'\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)')
OSC_8BIT_RE = re.compile(br'\x9d[^\x9c]*\x9c')
CSI_7BIT_RE = re.compile(br'\x1b\[[0-?]*[ -/]*[@-~]')
CSI_8BIT_RE = re.compile(br'\x9b[0-?]*[ -/]*[@-~]')
ESC_SINGLE_RE = re.compile(br'\x1b[@-Z\\-_]')
CONTROL_RE = re.compile(br'[\x00-\x08\x0b-\x1a\x1c-\x1f\x7f]')
ASCII_HIDE_RE = re.compile(br'[\x09\x0d]')

REMOVABLE_CODEPOINTS = {
    0x200b,
    0x200c,
    0x200d,
    0x200e,
    0x200f,
    0x202a,
    0x202b,
    0x202c,
    0x202d,
    0x202e,
    0x2066,
    0x2067,
    0x2068,
    0x2069,
    0xfeff,
}


def gate(part: int, total: int, chunk: str) -> str:
    value = part * 17 + total * 11 + len(chunk) * 13
    for char in chunk:
        value ^= ord(char)
        value = (value * 33 + 7) & 0xFF
    return f"{value:02x}"


def sanitize(raw: bytes) -> str:
    cleaned = raw.replace(b"\xef\xbb\xbf", b"")
    cleaned = OSC_7BIT_RE.sub(b"", cleaned)
    cleaned = OSC_8BIT_RE.sub(b"", cleaned)
    cleaned = CSI_7BIT_RE.sub(b"", cleaned)
    cleaned = CSI_8BIT_RE.sub(b"", cleaned)
    cleaned = ESC_SINGLE_RE.sub(b"", cleaned)
    cleaned = CONTROL_RE.sub(b"", cleaned)
    cleaned = ASCII_HIDE_RE.sub(b"", cleaned)
    cleaned = cleaned.replace(b"\x9c", b"").replace(b"\x9d", b"")
    text = cleaned.decode("utf-8", errors="ignore")
    text = unicodedata.normalize("NFKC", text)
    return "".join(char for char in text if ord(char) not in REMOVABLE_CODEPOINTS)


def collect_stream(host: str, port: int, timeout: float = 10.0) -> bytes:
    chunks = []
    deadline = time.monotonic() + timeout
    with socket.create_connection((host, port), timeout=5.0) as sock:
        sock.settimeout(1.0)
        while time.monotonic() < deadline:
            try:
                chunk = sock.recv(8192)
            except socket.timeout:
                continue
            if not chunk:
                break
            chunks.append(chunk)
            text = sanitize(b"".join(chunks))
            parts = recover_parts(text)
            if parts and len(parts) == next(iter(parts.values()))[1]:
                return b"".join(chunks)
    return b"".join(chunks)


def recover_parts(text: str) -> dict[int, tuple[str, int]]:
    found: dict[int, tuple[str, int]] = {}

    for match in FRAGMENT_RE.finditer(text):
        part = int(match.group(1))
        total = int(match.group(2))
        gate_value = match.group(3)
        chunk = match.group(4)
        if gate(part, total, chunk) != gate_value:
            continue
        found[part] = (chunk, total)

    return found


def assemble_flag(parts: dict[int, tuple[str, int]]) -> str:
    if not parts:
        raise AssertionError("no authentic flag fragments found")
    totals = {total for _, total in parts.values()}
    if len(totals) != 1:
        raise AssertionError("inconsistent fragment totals")
    total = totals.pop()
    if len(parts) != total:
        raise AssertionError(f"expected {total} parts, found {len(parts)}")
    assembled = "".join(parts[index][0] for index in range(1, total + 1))
    if not FLAG_RE.fullmatch(assembled):
        raise AssertionError("assembled flag has invalid format")
    return assembled


def main() -> int:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
    config = json.loads(config_path.read_text(encoding="utf-8"))

    try:
        raw = collect_stream(config["host"], int(config["port"]))
        text = sanitize(raw)
        parts = recover_parts(text)
        flag = assemble_flag(parts)
    except (OSError, ValueError, KeyError, AssertionError) as exc:
        print(exc, file=sys.stderr)
        return 1

    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
