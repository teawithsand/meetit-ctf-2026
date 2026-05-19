#!/usr/bin/env python3

import json
import re
import sys
from pathlib import Path

import requests


FLAG_RE = re.compile(r"FLAG\{[^}]+\}")
TARGET_RE = re.compile(r'data-target-digest="([0-9a-f]{32})"', re.IGNORECASE)
ROUND_CONSTANTS_RE = re.compile(r'"([0-9a-f]{32})"')


def load_config() -> dict:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
    return json.loads(config_path.read_text(encoding="utf-8"))


def fetch_public_artifacts(base_url: str):
    session = requests.Session()
    landing_page = session.get(f"{base_url}/", timeout=10)
    landing_page.raise_for_status()
    match = TARGET_RE.search(landing_page.text)
    if not match:
        raise AssertionError("target digest not found on landing page")
    target_digest_hex = match.group(1).lower()

    script_response = session.get(f"{base_url}/static/loophash.js", timeout=10)
    script_response.raise_for_status()
    round_constants = [bytes.fromhex(value) for value in ROUND_CONSTANTS_RE.findall(script_response.text)]
    if len(round_constants) != 64:
        raise AssertionError("expected 64 round constants in public JavaScript")
    return session, target_digest_hex, round_constants


def gf_mul(a: int, b: int) -> int:
    product = 0
    multiplicand = a & 0xFF
    multiplier = b & 0xFF
    for _ in range(8):
        if multiplier & 1:
            product ^= multiplicand
        carry = multiplicand & 0x80
        multiplicand = (multiplicand << 1) & 0xFF
        if carry:
            multiplicand ^= 0x1B
        multiplier >>= 1
    return product


def sbox(state: bytes) -> bytes:
    return bytes(gf_mul(byte, 7) ^ 0x5A for byte in state)


def permute(state: bytes) -> bytes:
    return state[2:] + state[:2]


def compress(state: bytes, block: bytes, round_constants) -> bytes:
    current = state
    for round_constant in round_constants:
        current = bytes(left ^ right ^ constant for left, right, constant in zip(current, block, round_constant))
        current = sbox(current)
        current = permute(current)
    return current


def looppad(message: bytes) -> bytes:
    original_length = len(message) * 8
    padded = bytearray(message)
    padded.append(0x80)
    while (len(padded) + 8) % 16 != 0:
        padded.append(0x00)
    padded.extend(original_length.to_bytes(8, "big"))
    return bytes(padded)


def loopy_hash(message: bytes, round_constants) -> bytes:
    state = bytes(16)
    padded = looppad(message)
    for offset in range(0, len(padded), 16):
        state = compress(state, padded[offset:offset + 16], round_constants)
    return state


def bit_at(buffer: bytes, bit_position: int) -> int:
    byte_index, bit_index = divmod(bit_position, 8)
    return (buffer[byte_index] >> (7 - bit_index)) & 1


def solve_linear_system(rows, rhs_bits):
    pivot_row = 0
    pivot_columns = []
    for column in range(128):
        pivot_bit = 1 << (127 - column)
        pivot_index = None
        for candidate in range(pivot_row, 128):
            if rows[candidate] & pivot_bit:
                pivot_index = candidate
                break
        if pivot_index is None:
            continue

        rows[pivot_row], rows[pivot_index] = rows[pivot_index], rows[pivot_row]
        rhs_bits[pivot_row], rhs_bits[pivot_index] = rhs_bits[pivot_index], rhs_bits[pivot_row]
        pivot_columns.append(column)

        for candidate in range(128):
            if candidate != pivot_row and (rows[candidate] & pivot_bit):
                rows[candidate] ^= rows[pivot_row]
                rhs_bits[candidate] ^= rhs_bits[pivot_row]

        pivot_row += 1
        if pivot_row == 128:
            break

    if pivot_row != 128:
        raise AssertionError("public affine map is not full rank")

    solution = 0
    for row_index, column in enumerate(pivot_columns):
        if rhs_bits[row_index]:
            solution |= 1 << (127 - column)
    return solution.to_bytes(16, "big")


def recover_preimage(target_digest_hex: str, round_constants):
    target_digest = bytes.fromhex(target_digest_hex)

    zero_digest = loopy_hash(bytes(16), round_constants)
    columns = []
    for bit_position in range(128):
        basis = bytearray(16)
        basis[bit_position // 8] = 1 << (7 - (bit_position % 8))
        digest = loopy_hash(bytes(basis), round_constants)
        columns.append(bytes(left ^ right for left, right in zip(digest, zero_digest)))

    rhs = bytes(left ^ right for left, right in zip(target_digest, zero_digest))

    rows = []
    rhs_bits = []
    for output_bit in range(128):
        mask = 0
        for input_bit, column in enumerate(columns):
            if bit_at(column, output_bit):
                mask |= 1 << (127 - input_bit)
        rows.append(mask)
        rhs_bits.append(bit_at(rhs, output_bit))

    return solve_linear_system(rows, rhs_bits)


def submit_solution(session: requests.Session, base_url: str, candidate: bytes):
    response = session.post(
        f"{base_url}/verify",
        json={"message": candidate.hex()},
        timeout=10,
    )
    response.raise_for_status()
    payload = response.json()
    if not payload.get("success"):
        raise AssertionError(payload.get("message", payload.get("error", "submission failed")))
    flag = payload.get("flag", "").strip()
    if not FLAG_RE.fullmatch(flag):
        raise AssertionError("invalid flag format")
    return flag


def main() -> int:
    config = load_config()
    base_url = config["base_url"]
    try:
        session, target_digest_hex, round_constants = fetch_public_artifacts(base_url)
        candidate = recover_preimage(target_digest_hex, round_constants)
        flag = submit_solution(session, base_url, candidate)
    except (requests.RequestException, ValueError, AssertionError) as exc:
        print(exc, file=sys.stderr)
        return 1

    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
