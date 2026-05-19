#!/usr/bin/env python3

import io
import os
import struct
import tarfile
import zlib
from pathlib import Path


PNG_NAME = "my_innocent_little_stash.png"


def make_chunk(chunk_type: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload))
        + chunk_type
        + payload
        + struct.pack(">I", zlib.crc32(chunk_type + payload) & 0xFFFFFFFF)
    )


def build_png() -> bytes:
    width = 1
    height = 1
    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = make_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    raw_scanline = b"\x00" + b"\xb6\xc8\xd6"
    idat = make_chunk(b"IDAT", zlib.compress(raw_scanline, level=9))
    iend = make_chunk(b"IEND", b"")
    return signature + ihdr + idat + iend


def build_tar(flag: str) -> bytes:
    blob = io.BytesIO()
    with tarfile.open(fileobj=blob, mode="w") as archive:
        readme_data = b"Quarterly keepsake export."
        readme_info = tarfile.TarInfo("stash/notes.txt")
        readme_info.size = len(readme_data)
        archive.addfile(readme_info, io.BytesIO(readme_data))

        flag_data = (flag + "\n").encode("utf-8")
        flag_info = tarfile.TarInfo("stash/private/message.txt")
        flag_info.size = len(flag_data)
        archive.addfile(flag_info, io.BytesIO(flag_data))
    return blob.getvalue()


def main() -> None:
    flag = os.environ["FLAG"]
    output_dir = Path(__file__).resolve().parent / "out"
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact = build_png() + build_tar(flag)
    (output_dir / PNG_NAME).write_bytes(artifact)


if __name__ == "__main__":
    main()
