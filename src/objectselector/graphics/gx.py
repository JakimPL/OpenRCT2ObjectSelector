import struct
from dataclasses import dataclass
from enum import IntFlag
from typing import Final

import numpy as np

from objectselector.errors import CorruptChunkError
from objectselector.formats.binary import ByteReader
from objectselector.graphics.colors import Color
from objectselector.graphics.palette import IndexArray
from objectselector.graphics.sprite import Sprite, empty_sprite

ELEMENT_LAYOUT: Final = struct.Struct("<IhhhhHH")
TABLE_HEADER: Final = struct.Struct("<II")
ROW_OFFSET: Final = struct.Struct("<H")
RUN_LENGTH_MASK: Final = 0x7F
LAST_RUN_FLAG: Final = 0x80
PALETTE_COLOR_SIZE: Final = 3


class ElementFlag(IntFlag):
    HAS_TRANSPARENCY = 1 << 0
    ONE = 1 << 1
    RLE_COMPRESSION = 1 << 2
    PALETTE = 1 << 3
    HAS_ZOOM_SPRITE = 1 << 4
    NO_ZOOM_DRAW = 1 << 5


@dataclass(frozen=True, slots=True)
class GxElement:
    """Header of one image in a g1-format image table."""

    offset: int
    width: int
    height: int
    x_offset: int
    y_offset: int
    flags: ElementFlag
    zoomed_offset: int

    @property
    def is_palette(self) -> bool:
        return ElementFlag.PALETTE in self.flags

    @property
    def is_rle(self) -> bool:
        return ElementFlag.RLE_COMPRESSION in self.flags


@dataclass(frozen=True)
class GxArchive:
    """An image table and its pixel data, as stored in g1.dat, LGX files and legacy DAT objects."""

    elements: tuple[GxElement, ...]
    data: bytes

    def __len__(self) -> int:
        return len(self.elements)

    def sprite(self, index: int) -> Sprite:
        return decode_element(self.elements[index], self.data)

    def palette_colors(self, index: int) -> tuple[Color, ...]:
        """Reads an entry that holds palette colors, as red, green and blue; other entries hold no colors."""
        if not 0 <= index < len(self.elements) or not self.elements[index].is_palette:
            return ()
        element = self.elements[index]
        colors = self.data[element.offset : element.offset + element.width * PALETTE_COLOR_SIZE]
        return tuple(
            (colors[start + 2], colors[start + 1], colors[start])
            for start in range(0, len(colors) - PALETTE_COLOR_SIZE + 1, PALETTE_COLOR_SIZE)
        )

    def sprites(self) -> list[Sprite]:
        return [self.sprite(index) for index in range(len(self.elements))]


def read_element(reader: ByteReader) -> GxElement:
    raw = reader.read_bytes(ELEMENT_LAYOUT.size)
    offset, width, height, x_offset, y_offset, flags, zoomed_offset = ELEMENT_LAYOUT.unpack(raw)
    return GxElement(
        offset=offset,
        width=width,
        height=height,
        x_offset=x_offset,
        y_offset=y_offset,
        flags=ElementFlag(flags),
        zoomed_offset=zoomed_offset,
    )


def read_elements(reader: ByteReader, count: int) -> tuple[GxElement, ...]:
    reader.require(count * ELEMENT_LAYOUT.size)
    return tuple(read_element(reader) for _ in range(count))


def read_image_table(reader: ByteReader) -> GxArchive:
    """Reads a counted image table from the reader's position to the end of its buffer.

    The data length stored in the header is a hint: OpenRCT2 reads whatever follows the headers and pads short
    tables with zeros, and so does this reader.
    """
    count = reader.read_uint32()
    declared_size = reader.read_uint32()
    elements = read_elements(reader, count)
    data = reader.read_bytes(reader.remaining)
    if len(data) < declared_size:
        data = data + bytes(declared_size - len(data))
    return GxArchive(elements=elements, data=data)


def read_gx(data: bytes) -> GxArchive:
    return read_image_table(ByteReader(data))


def read_split_archive(index_data: bytes, pixel_data: bytes) -> GxArchive:
    """Reads an archive whose headers and pixels live in separate files, such as RCT1's csg1i.dat and csg1.dat."""
    reader = ByteReader(index_data)
    elements = read_elements(reader, len(index_data) // ELEMENT_LAYOUT.size)
    return GxArchive(elements=elements, data=pixel_data)


def decode_element(element: GxElement, data: bytes) -> Sprite:
    if element.is_palette or element.width <= 0 or element.height <= 0:
        return empty_sprite()
    if element.is_rle:
        pixels = decode_rle(element, data)
    else:
        pixels = decode_raw(element, data)
    return Sprite(pixels=pixels, x_offset=element.x_offset, y_offset=element.y_offset)


def decode_raw(element: GxElement, data: bytes) -> IndexArray:
    size = element.width * element.height
    chunk = data[element.offset : element.offset + size]
    if len(chunk) < size:
        chunk = chunk + bytes(size - len(chunk))
    return np.frombuffer(chunk, dtype=np.uint8).reshape(element.height, element.width).copy()


def decode_rle(element: GxElement, data: bytes) -> IndexArray:
    """Decodes RCT2 run-length sprites: a row offset table, then per row a list of (length, x, pixels) runs."""
    pixels = np.zeros((element.height, element.width), dtype=np.uint8)
    for row in range(element.height):
        table_position = element.offset + row * ROW_OFFSET.size
        if table_position + ROW_OFFSET.size > len(data):
            raise CorruptChunkError(table_position)
        position = element.offset + ROW_OFFSET.unpack_from(data, table_position)[0]
        decode_rle_row(pixels[row], data, position)
    return pixels


def decode_rle_row(row: IndexArray, data: bytes, position: int) -> None:
    width = row.shape[0]
    while True:
        if position + 2 > len(data):
            raise CorruptChunkError(position)
        header = data[position]
        start = data[position + 1]
        length = header & RUN_LENGTH_MASK
        run = data[position + 2 : position + 2 + length]
        end = min(start + len(run), width)
        if start < end:
            row[start:end] = np.frombuffer(run[: end - start], dtype=np.uint8)
        position += 2 + length
        if header & LAST_RUN_FLAG:
            return


def write_gx(sprites: tuple[Sprite, ...]) -> bytes:
    """Writes sprites as an uncompressed image table, the form ``$LGX:`` image references load.

    Each sprite keeps its offsets and is flagged as having transparency, so index 0 stays see-through.
    """
    headers: list[bytes] = []
    data = bytearray()
    for sprite in sprites:
        headers.append(
            ELEMENT_LAYOUT.pack(
                len(data),
                sprite.width,
                sprite.height,
                sprite.x_offset,
                sprite.y_offset,
                ElementFlag.HAS_TRANSPARENCY,
                0,
            )
        )
        data += sprite.pixels.astype(np.uint8).tobytes()
    return TABLE_HEADER.pack(len(sprites), len(data)) + b"".join(headers) + bytes(data)
