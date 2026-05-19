#!/usr/bin/env python3

import struct
import sys


def parse_bmp_header(data):
    if len(data) < 54:
        raise ValueError("File too small to be a valid BMP file")

    if data[0:2] != b"BM":
        raise ValueError("Invalid BMP signature")

    width = struct.unpack("<i", data[18:22])[0]
    height = struct.unpack("<i", data[22:26])[0]
    bits_per_pixel = struct.unpack("<H", data[28:30])[0]
    pixel_data_offset = struct.unpack("<I", data[10:14])[0]

    if bits_per_pixel != 24:
        raise ValueError("Only 24-bit BMP files are supported")

    return {
        "width": abs(width),
        "height": abs(height),
        "bits_per_pixel": bits_per_pixel,
        "pixel_data_offset": pixel_data_offset,
    }


def calculate_padding(width, bytes_per_pixel=3):
    row_size = width * bytes_per_pixel
    return (4 - (row_size % 4)) % 4


def extract_data_from_bytes(bmp_data):
    header = parse_bmp_header(bmp_data)
    bytes_per_pixel = header["bits_per_pixel"] // 8
    padding_per_row = calculate_padding(header["width"], bytes_per_pixel)

    if padding_per_row == 0:
        raise ValueError("This BMP file has no padding bytes")

    pixel_offset = header["pixel_data_offset"]
    row_size = header["width"] * bytes_per_pixel
    full_row_size = row_size + padding_per_row
    padding_bytes = bytearray()

    for row in range(header["height"]):
        row_start = pixel_offset + (row * full_row_size)
        padding_start = row_start + row_size
        padding_bytes.extend(bmp_data[padding_start:padding_start + padding_per_row])

    if len(padding_bytes) < 4:
        raise ValueError("Not enough padding bytes to contain a message")

    message_length = struct.unpack("<I", padding_bytes[0:4])[0]
    if message_length > len(padding_bytes) - 4:
        raise ValueError("Invalid hidden message length")

    return padding_bytes[4:4 + message_length].decode("utf-8")


def main():
    if len(sys.argv) != 2:
        print("Usage: python extract_data.py <input.bmp>")
        sys.exit(1)

    with open(sys.argv[1], "rb") as handle:
        print(extract_data_from_bytes(handle.read()))


if __name__ == "__main__":
    main()
