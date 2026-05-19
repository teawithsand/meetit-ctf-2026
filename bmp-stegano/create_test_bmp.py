#!/usr/bin/env python3

import struct
import sys


def create_test_bmp(filename, width=101, height=100):
    bytes_per_pixel = 3
    row_size = width * bytes_per_pixel
    padding = (4 - (row_size % 4)) % 4
    full_row_size = row_size + padding

    pixel_data_size = full_row_size * height
    pixel_data_offset = 54
    file_size = pixel_data_offset + pixel_data_size

    file_header = bytearray()
    file_header += b"BM"
    file_header += struct.pack("<I", file_size)
    file_header += struct.pack("<H", 0)
    file_header += struct.pack("<H", 0)
    file_header += struct.pack("<I", pixel_data_offset)

    dib_header = bytearray()
    dib_header += struct.pack("<I", 40)
    dib_header += struct.pack("<i", width)
    dib_header += struct.pack("<i", height)
    dib_header += struct.pack("<H", 1)
    dib_header += struct.pack("<H", 24)
    dib_header += struct.pack("<I", 0)
    dib_header += struct.pack("<I", pixel_data_size)
    dib_header += struct.pack("<i", 2835)
    dib_header += struct.pack("<i", 2835)
    dib_header += struct.pack("<I", 0)
    dib_header += struct.pack("<I", 0)

    pixel_data = bytearray()
    for y in range(height):
        for x in range(width):
            blue = (x * 255) // width
            green = (y * 255) // height
            red = ((x + y) * 255) // (width + height)
            pixel_data.append(blue)
            pixel_data.append(green)
            pixel_data.append(red)

        pixel_data += b"\x00" * padding

    with open(filename, "wb") as handle:
        handle.write(file_header)
        handle.write(dib_header)
        handle.write(pixel_data)


if __name__ == "__main__":
    output_path = sys.argv[1] if len(sys.argv) > 1 else "test_input.bmp"
    create_test_bmp(output_path)
