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


def calculate_capacity(width, height, bytes_per_pixel=3):
    padding_per_row = calculate_padding(width, bytes_per_pixel)
    total_padding = padding_per_row * height
    return total_padding, total_padding - 4


def hide_data_in_bmp(input_path, output_path, message):
    with open(input_path, "rb") as handle:
        bmp_data = bytearray(handle.read())

    header = parse_bmp_header(bmp_data)
    bytes_per_pixel = header["bits_per_pixel"] // 8
    padding_per_row = calculate_padding(header["width"], bytes_per_pixel)
    _, usable_bytes = calculate_capacity(header["width"], header["height"], bytes_per_pixel)

    if padding_per_row == 0:
        raise ValueError("This BMP file has no padding bytes")

    message_bytes = message.encode("utf-8")
    if len(message_bytes) > usable_bytes:
        raise ValueError("Message does not fit in the BMP padding")

    data_to_hide = struct.pack("<I", len(message_bytes)) + message_bytes

    pixel_offset = header["pixel_data_offset"]
    row_size = header["width"] * bytes_per_pixel
    full_row_size = row_size + padding_per_row
    data_index = 0

    for row in range(header["height"]):
        row_start = pixel_offset + (row * full_row_size)
        padding_start = row_start + row_size

        for padding_byte in range(padding_per_row):
            if data_index >= len(data_to_hide):
                break

            bmp_data[padding_start + padding_byte] = data_to_hide[data_index]
            data_index += 1

        if data_index >= len(data_to_hide):
            break

    with open(output_path, "wb") as handle:
        handle.write(bmp_data)


def main():
    if len(sys.argv) != 4:
        print("Usage: python hide_data.py <input.bmp> <output.bmp> <message>")
        sys.exit(1)

    hide_data_in_bmp(sys.argv[1], sys.argv[2], sys.argv[3])


if __name__ == "__main__":
    main()
