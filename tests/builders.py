import struct
from dataclasses import dataclass

ELEMENT = struct.Struct("<IhhhhHH")
RAW_FLAGS = 1
RLE_FLAGS = 1 | 4


@dataclass(frozen=True)
class RawImage:
    width: int
    height: int
    pixels: bytes
    x_offset: int
    y_offset: int


def encode_rle_rows(rows: list[list[tuple[int, bytes]]]) -> bytes:
    """Encodes rows given as lists of (x, pixels) runs into RCT2's RLE sprite layout."""
    bodies: list[bytes] = []
    for runs in rows:
        row_body = bytearray()
        for position, (start, pixels) in enumerate(runs):
            header = len(pixels) | (0x80 if position == len(runs) - 1 else 0)
            row_body += bytes([header, start]) + pixels
        bodies.append(bytes(row_body))
    table_size = 2 * len(rows)
    offsets: list[int] = []
    cursor = table_size
    for body in bodies:
        offsets.append(cursor)
        cursor += len(body)
    return b"".join(struct.pack("<H", offset) for offset in offsets) + b"".join(bodies)


def image_table(images: list[tuple[bytes, int, int, int, int, int]]) -> bytes:
    """Builds a counted image table from (data, width, height, x, y, flags) tuples."""
    headers = bytearray()
    data = bytearray()
    for payload, width, height, x_offset, y_offset, flags in images:
        headers += ELEMENT.pack(len(data), width, height, x_offset, y_offset, flags, 0)
        data += payload
    return struct.pack("<II", len(images), len(data)) + bytes(headers) + bytes(data)


def raw_image_table(images: list[RawImage]) -> bytes:
    return image_table(
        [(image.pixels, image.width, image.height, image.x_offset, image.y_offset, RAW_FLAGS) for image in images]
    )


def descriptor_bytes(flags: int, name: str, checksum: int) -> bytes:
    return struct.pack("<I", flags) + name.ljust(8).encode("latin-1") + struct.pack("<I", checksum)


def string_table(entries: dict[int, str]) -> bytes:
    body = bytearray()
    for language, text in entries.items():
        body += bytes([language]) + text.encode("cp1252") + b"\x00"
    return bytes(body) + b"\xff"


def dat_file(descriptor: bytes, body: bytes) -> bytes:
    """Wraps an object body in an uncompressed Sawyer chunk after its descriptor."""
    return descriptor + bytes([0]) + struct.pack("<I", len(body)) + body


def color_map_archive(entries: int) -> bytes:
    """A palette file whose entry ``n`` is a 256-byte table holding ``(position + n) % 256`` at each position.

    Color ``c`` lives at entry ``c + 10``, so its shades read back as the shade offsets plus ``c + 10``.
    """
    tables = [bytes((position + entry) % 256 for position in range(256)) for entry in range(entries)]
    return image_table([(table, 256, 1, 0, 0, 0) for table in tables])
