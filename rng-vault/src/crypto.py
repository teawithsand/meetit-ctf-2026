from __future__ import annotations

import base64
import json
import os
import random
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


KEY_LENGTH = 32
NONCE_LENGTH = 12
KEY = None


def derive_key(length: int = KEY_LENGTH) -> bytes:
    return bytes(random.getrandbits(8) for _ in range(length))


def load_or_create_key(secret_path: str | None = None) -> bytes:
    global KEY
    if KEY is not None:
        return KEY
    resolved_path = secret_path or os.environ.get("SECRET_KEY_PATH")
    path = Path(resolved_path) if resolved_path else Path(".vault-key")
    if path.exists():
        KEY = path.read_bytes()
        return KEY
    key = derive_key()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(key)
    KEY = key
    return KEY


def encrypt_text(value: str, secret_path: str | None = None) -> str:
    key = load_or_create_key(secret_path)
    nonce = os.urandom(NONCE_LENGTH)
    ciphertext = AESGCM(key).encrypt(nonce, value.encode("utf-8"), None)
    return json.dumps(
        {
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
        },
        separators=(",", ":"),
    )


def decrypt_payload(payload: str, secret_path: str | None = None) -> str:
    key = load_or_create_key(secret_path)
    message = json.loads(payload)
    nonce = base64.b64decode(message["nonce"].encode("ascii"))
    ciphertext = base64.b64decode(message["ciphertext"].encode("ascii"))
    plaintext = AESGCM(key).decrypt(nonce, ciphertext, None)
    return plaintext.decode("utf-8")
