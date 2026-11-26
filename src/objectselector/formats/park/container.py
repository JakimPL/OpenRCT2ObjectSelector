import struct
from dataclasses import dataclass, replace
from enum import IntEnum
from typing import Final

import zstandard

from objectselector import messages
from objectselector.errors import ParkFormatError
from objectselector.formats.park.hashing import fnv1a_words

PARK_MAGIC: Final = 0x4B524150
HEADER_LAYOUT: Final = struct.Struct("<IIIIQIQ8s20s")
CHUNK_LAYOUT: Final = struct.Struct("<IQQ")
HEADER_PADDING: Final = bytes(20)
ZSTD_LEVEL: Final = 10


class Compression(IntEnum):
    NONE = 0
    GZIP = 1
    ZSTD = 2


class ChunkId(IntEnum):
    AUTHORING = 0x01
    OBJECTS = 0x02
    SCENARIO = 0x03
    GENERAL = 0x04
    CLIMATE = 0x05
    PARK = 0x06
    RESEARCH = 0x08
    NOTIFICATIONS = 0x09
    INTERFACE = 0x20
    TILES = 0x30
    ENTITIES = 0x31
    RIDES = 0x32
    BANNERS = 0x33
    CHEATS = 0x36
    RESTRICTED_OBJECTS = 0x37
    PLUGIN_STORAGE = 0x38
    PREVIEW = 0x39
    PACKED_OBJECTS = 0x80


@dataclass(frozen=True)
class Chunk:
    identifier: int
    data: bytes


@dataclass(frozen=True)
class ParkContainer:
    """A ``.park`` file as an ordered list of chunks plus the format versions from its header."""

    target_version: int
    minimum_version: int
    chunks: tuple[Chunk, ...]

    def chunk(self, identifier: ChunkId) -> bytes:
        for chunk in self.chunks:
            if chunk.identifier == identifier:
                return chunk.data
        raise ParkFormatError(messages.PARK_CHUNK_MISSING)

    def find(self, identifier: ChunkId) -> bytes | None:
        """The data of a chunk, or ``None`` for a park written without it."""
        return next((chunk.data for chunk in self.chunks if chunk.identifier == identifier), None)

    def with_chunk(self, identifier: ChunkId, data: bytes) -> "ParkContainer":
        """Replaces a chunk where it sits, or adds it at the end for a park written without it."""
        if self.find(identifier) is None:
            return replace(self, chunks=(*self.chunks, Chunk(identifier, data)))
        chunks = tuple(Chunk(identifier, data) if chunk.identifier == identifier else chunk for chunk in self.chunks)
        return replace(self, chunks=chunks)


def decompress(compression: int, payload: bytes, uncompressed_size: int) -> bytes:
    match compression:
        case Compression.NONE:
            return payload
        case Compression.ZSTD:
            return zstandard.ZstdDecompressor().decompress(payload, max_output_size=uncompressed_size)
        case _:
            raise ParkFormatError(messages.UNSUPPORTED_PARK_COMPRESSION.format(compression=compression))


def open_park(data: bytes, *, verify: bool) -> ParkContainer:
    if len(data) < HEADER_LAYOUT.size:
        raise ParkFormatError(messages.NOT_A_PARK)
    magic, target, minimum, count, uncompressed_size, compression, compressed_size, checksum, _ = (
        HEADER_LAYOUT.unpack_from(data, 0)
    )
    if magic != PARK_MAGIC:
        raise ParkFormatError(messages.NOT_A_PARK)
    table_end = HEADER_LAYOUT.size + count * CHUNK_LAYOUT.size
    entries = [CHUNK_LAYOUT.unpack_from(data, HEADER_LAYOUT.size + index * CHUNK_LAYOUT.size) for index in range(count)]
    body = decompress(compression, data[table_end : table_end + compressed_size], uncompressed_size)
    if verify and fnv1a_words(body) != checksum:
        raise ParkFormatError(messages.PARK_CHECKSUM_MISMATCH)
    chunks = tuple(Chunk(identifier, body[offset : offset + length]) for identifier, offset, length in entries)
    return ParkContainer(target_version=target, minimum_version=minimum, chunks=chunks)


def read_park(data: bytes) -> ParkContainer:
    """Reads a park and checks its checksum, as OpenRCT2 does on loading."""
    return open_park(data, verify=True)


def peek_park(data: bytes) -> ParkContainer:
    """Reads a park for looking only, leaving the checksum unchecked; large saves take seconds to verify."""
    return open_park(data, verify=False)


def write_park(container: ParkContainer) -> bytes:
    """Serializes the chunks, compressing with zstd when that makes the file smaller, as OpenRCT2 does."""
    body = b"".join(chunk.data for chunk in container.chunks)
    table = bytearray()
    offset = 0
    for chunk in container.chunks:
        table += CHUNK_LAYOUT.pack(chunk.identifier, offset, len(chunk.data))
        offset += len(chunk.data)
    compressed = zstandard.ZstdCompressor(level=ZSTD_LEVEL, write_content_size=False, write_checksum=False).compress(
        body
    )
    compression, payload = (Compression.ZSTD, compressed) if len(compressed) < len(body) else (Compression.NONE, body)
    header = HEADER_LAYOUT.pack(
        PARK_MAGIC,
        container.target_version,
        container.minimum_version,
        len(container.chunks),
        len(body),
        compression,
        len(payload),
        fnv1a_words(body),
        HEADER_PADDING,
    )
    return header + bytes(table) + payload
