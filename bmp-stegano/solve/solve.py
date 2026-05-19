#!/usr/bin/env python3

import json
import re
import struct
import sys
from pathlib import Path

import requests


def parse_bmp_header(data):
    if len(data) < 54:
        raise ValueError("file too small to be a valid BMP")

    if data[0:2] != b"BM":
        raise ValueError("invalid BMP signature")

    width = struct.unpack("<i", data[18:22])[0]
    height = struct.unpack("<i", data[22:26])[0]
    bits_per_pixel = struct.unpack("<H", data[28:30])[0]
    pixel_data_offset = struct.unpack("<I", data[10:14])[0]

    if bits_per_pixel != 24:
        raise ValueError("only 24-bit BMP files are supported")

    return {
        "width": abs(width),
        "height": abs(height),
        "bits_per_pixel": bits_per_pixel,
        "pixel_data_offset": pixel_data_offset,
    }


def calculate_padding(width, bytes_per_pixel=3):
    row_size = width * bytes_per_pixel
    return (4 - (row_size % 4)) % 4


def extract_hidden_message(bmp_data):
    header = parse_bmp_header(bmp_data)
    bytes_per_pixel = header["bits_per_pixel"] // 8
    padding_per_row = calculate_padding(header["width"], bytes_per_pixel)
    row_size = header["width"] * bytes_per_pixel
    full_row_size = row_size + padding_per_row

    if padding_per_row == 0:
        raise ValueError("bitmap has no row padding")

    padding_bytes = bytearray()
    for row in range(header["height"]):
        row_start = header["pixel_data_offset"] + (row * full_row_size)
        padding_start = row_start + row_size
        padding_bytes.extend(bmp_data[padding_start:padding_start + padding_per_row])

    if len(padding_bytes) < 4:
        raise ValueError("bitmap does not contain enough padding bytes")

    message_length = struct.unpack("<I", padding_bytes[0:4])[0]
    if message_length == 0 or message_length > len(padding_bytes) - 4:
        raise ValueError("invalid hidden message length")

    return padding_bytes[4:4 + message_length].decode("utf-8")


def main():
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("config.json")
    with config_path.open("r", encoding="utf-8") as handle:
        base_url = json.load(handle)["base_url"]

    try:
        response = requests.get(f"{base_url}/manifest.bmp", timeout=10)
        response.raise_for_status()
        flag = extract_hidden_message(response.content).strip()
        assert re.fullmatch(r"FLAG\{[^}]+\}", flag), "invalid flag format"
    except (requests.RequestException, ValueError, AssertionError) as exc:
        print(exc, file=sys.stderr)
        return 1

    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
