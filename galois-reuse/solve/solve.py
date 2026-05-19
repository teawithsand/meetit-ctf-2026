#!/usr/bin/env python3

import json
import re
import sys
from pathlib import Path

import requests


FLAG_RE = re.compile(r"FLAG\{[^}]+\}")
IDENTITY = 1 << 127
REDUCTION = 0xE1000000000000000000000000000000
TARGET_PLAINTEXT = b"GIVEFLAG"
CHOSEN_PLAINTEXT = b"ROTATION"


def load_config() -> dict[str, str]:
	config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
	return json.loads(config_path.read_text(encoding="utf-8"))


def xor_bytes(left: bytes, right: bytes) -> bytes:
	return bytes(a ^ b for a, b in zip(left, right))


def bytes_to_field(block: bytes) -> int:
	return int.from_bytes(block, "big")


def field_to_bytes(value: int) -> bytes:
	return value.to_bytes(16, "big")


def gf_mul(left: int, right: int) -> int:
	result = 0
	v = right
	for bit_index in range(128):
		if left & (1 << (127 - bit_index)):
			result ^= v
		if v & 1:
			v = (v >> 1) ^ REDUCTION
		else:
			v >>= 1
	return result


def gf_pow(base: int, exponent: int) -> int:
	result = IDENTITY
	value = base
	power = exponent
	while power:
		if power & 1:
			result = gf_mul(result, value)
		value = gf_mul(value, value)
		power >>= 1
	return result


def gf_inverse(value: int) -> int:
	if value == 0:
		raise AssertionError("cannot invert zero in GHASH field")
	return gf_pow(value, (1 << 128) - 2)


def gf_square_root(value: int) -> int:
	root = value
	for _ in range(127):
		root = gf_mul(root, root)
	return root


def ghash_single(ciphertext: bytes, h: int) -> int:
	block = bytes_to_field(ciphertext.ljust(16, b"\x00"))
	length_block = (len(ciphertext) * 8) & ((1 << 64) - 1)
	return gf_mul(gf_mul(block, h) ^ length_block, h)


def get_json(session: requests.Session, url: str) -> dict:
	response = session.get(url, timeout=10)
	response.raise_for_status()
	return response.json()


def post_json(session: requests.Session, url: str, payload: dict[str, str]) -> dict:
	response = session.post(url, json=payload, timeout=10)
	response.raise_for_status()
	return response.json()


def parse_token(payload: dict[str, str]) -> tuple[bytes, bytes]:
	return bytes.fromhex(payload["ciphertext"]), bytes.fromhex(payload["tag"])


def recover_ghash_key(sample_ciphertext: bytes, sample_tag: bytes, chosen_ciphertext: bytes, chosen_tag: bytes) -> int:
	delta_ciphertext = bytes_to_field(xor_bytes(sample_ciphertext, chosen_ciphertext).ljust(16, b"\x00"))
	delta_tag = bytes_to_field(xor_bytes(sample_tag, chosen_tag))
	if delta_ciphertext == 0:
		raise AssertionError("ciphertext delta is zero; choose a different plaintext")
	h_squared = gf_mul(delta_tag, gf_inverse(delta_ciphertext))
	h = gf_square_root(h_squared)
	assert gf_mul(h, h) == h_squared
	return h


def main() -> int:
	config = load_config()
	base_url = config["base_url"].rstrip("/")
	try:
		with requests.Session() as session:
			sample_payload = get_json(session, f"{base_url}/api/sample")
			sample_plaintext = sample_payload["plaintext"].encode("ascii")
			sample_ciphertext, sample_tag = parse_token(sample_payload["token"])

			chosen_payload = post_json(session, f"{base_url}/api/seal", {"plaintext": CHOSEN_PLAINTEXT.hex()})
			chosen_ciphertext, chosen_tag = parse_token(chosen_payload)

			assert len(sample_plaintext) == len(CHOSEN_PLAINTEXT) == len(TARGET_PLAINTEXT)
			assert len(sample_ciphertext) == len(chosen_ciphertext) == len(TARGET_PLAINTEXT)

			keystream = xor_bytes(CHOSEN_PLAINTEXT, chosen_ciphertext)
			forged_ciphertext = xor_bytes(TARGET_PLAINTEXT, keystream)

			h = recover_ghash_key(sample_ciphertext, sample_tag, chosen_ciphertext, chosen_tag)

			tag_mask = bytes_to_field(sample_tag) ^ ghash_single(sample_ciphertext, h)
			forged_tag = field_to_bytes(tag_mask ^ ghash_single(forged_ciphertext, h))

			submit_payload = post_json(
				session,
				f"{base_url}/api/submit",
				{"ciphertext": forged_ciphertext.hex(), "tag": forged_tag.hex()},
			)
			flag = FLAG_RE.search(submit_payload.get("flag", ""))
			assert flag is not None, submit_payload
			print(flag.group(0))
			return 0
	except (AssertionError, KeyError, ValueError, requests.RequestException) as exc:
		print(exc, file=sys.stderr)
		return 1


if __name__ == "__main__":
	raise SystemExit(main())
