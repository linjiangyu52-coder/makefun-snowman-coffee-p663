#!/usr/bin/env python3
"""Entry for make.fun: One Image: A Snowman Waiting in Line for Hot Coffee.

The artwork (snowman.png, a square 1024x1024 picture) shows a snowman
standing patiently in the queue inside a coffee shop, empty cup in his
twig hand, gazing at the steaming coffee at the counter while he quietly
melts into a puddle and the customer behind him steps around it.

This program validates the PNG against the competition gate -- a whole
PNG whose every chunk CRC verifies, square, at most 1024x1024 pixels and
at most 1 MiB -- and then writes it to /output/entry.png.

Standard library only; no third-party packages are required.
"""

import binascii
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "snowman.png")
OUTPUT = "/output/entry.png"
MAX_SIDE = 1024
MAX_BYTES = 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def iter_chunks(data):
    """Yield (chunk_type, chunk_data) for each chunk, verifying CRCs.

    Raises ValueError on a truncated file, a bad CRC, or trailing bytes
    after the IEND chunk, so a half-written or corrupted picture can
    never slip through to the judges.
    """
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("missing PNG signature")
    pos = len(PNG_SIGNATURE)
    seen_iend = False
    while pos < len(data):
        if pos + 8 > len(data):
            raise ValueError("truncated chunk header")
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        chunk_type = data[pos + 4:pos + 8]
        start = pos + 8
        end = start + length
        if end + 4 > len(data):
            raise ValueError(f"truncated {chunk_type!r} chunk")
        chunk_data = data[start:end]
        (stored_crc,) = struct.unpack(">I", data[end:end + 4])
        actual_crc = binascii.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if actual_crc != stored_crc:
            raise ValueError(f"CRC mismatch in {chunk_type!r} chunk")
        yield chunk_type, chunk_data
        pos = end + 4
        if chunk_type == b"IEND":
            seen_iend = True
            break
    if not seen_iend:
        raise ValueError("PNG has no IEND chunk")
    if pos != len(data):
        raise ValueError("trailing bytes after IEND chunk")


def validate(data):
    """Check the picture against the gate; return (width, height)."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"{len(data)} bytes is over the 1 MiB gate")
    width = height = None
    for chunk_type, chunk_data in iter_chunks(data):
        if chunk_type == b"IHDR":
            if len(chunk_data) != 13:
                raise ValueError("IHDR chunk has the wrong length")
            width, height = struct.unpack(">II", chunk_data[:8])
    if width is None:
        raise ValueError("PNG has no IHDR chunk")
    if width != height:
        raise ValueError(f"picture is {width}x{height}, not square")
    if width > MAX_SIDE:
        raise ValueError(f"picture is {width}x{height}, over the 1024 gate")
    return width, height


def write_atomically(path, data):
    """Write data to path via a temp file so readers never see a partial PNG."""
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    tmp_path = path + ".tmp"
    with open(tmp_path, "wb") as fh:
        fh.write(data)
    os.replace(tmp_path, path)


def main():
    with open(SOURCE, "rb") as fh:
        data = fh.read()
    try:
        width, height = validate(data)
    except ValueError as err:
        print(f"snowman.png failed validation: {err}", file=sys.stderr)
        return 1
    write_atomically(OUTPUT, data)
    print(f"wrote {OUTPUT}: {width}x{height}, {len(data)} bytes, CRCs verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
