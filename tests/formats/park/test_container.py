import struct

import pytest

from objectselector.errors import ParkFormatError
from objectselector.formats.park.container import (
    HEADER_LAYOUT,
    PARK_MAGIC,
    ChunkId,
    Compression,
    ParkContainer,
    peek_park,
    read_park,
    write_park,
)


def test_round_trip_keeps_chunks_and_versions(container: ParkContainer) -> None:
    data = write_park(container)
    assert HEADER_LAYOUT.unpack_from(data, 0)[5] == Compression.ZSTD
    assert read_park(data) == container


def test_incompressible_data_is_stored_plainly() -> None:
    container = ParkContainer(target_version=63, minimum_version=57, chunks=())
    data = write_park(container)
    assert HEADER_LAYOUT.unpack_from(data, 0)[5] == Compression.NONE
    assert read_park(data) == container


def test_with_chunk_replaces_one_chunk(container: ParkContainer) -> None:
    updated = container.with_chunk(ChunkId.OBJECTS, b"new")
    assert updated.chunk(ChunkId.OBJECTS) == b"new"
    assert updated.chunk(ChunkId.AUTHORING) == container.chunk(ChunkId.AUTHORING)


def test_missing_chunk_raises(container: ParkContainer) -> None:
    with pytest.raises(ParkFormatError):
        container.chunk(ChunkId.RESEARCH)


@pytest.mark.parametrize("data", [b"short", b"NOPE" + bytes(100)])
def test_non_park_data_raises(data: bytes) -> None:
    with pytest.raises(ParkFormatError):
        read_park(data)


def test_damaged_body_raises(container: ParkContainer) -> None:
    data = bytearray(write_park(ParkContainer(target_version=63, minimum_version=57, chunks=container.chunks[:1])))
    if HEADER_LAYOUT.unpack_from(data, 0)[5] == Compression.NONE:
        data[-1] ^= 0xFF
    else:
        data[36] ^= 0xFF
    with pytest.raises(ParkFormatError):
        read_park(bytes(data))


def test_unknown_compression_raises() -> None:
    header = HEADER_LAYOUT.pack(PARK_MAGIC, 63, 57, 0, 0, Compression.GZIP, 0, bytes(8), bytes(20))
    with pytest.raises(ParkFormatError):
        read_park(header + struct.pack("<I", 0))


def test_peeking_reads_a_park_without_checking_its_checksum(container: ParkContainer) -> None:
    data = bytearray(write_park(container))
    data[40:48] = bytes(8)
    assert peek_park(bytes(data)) == container
    with pytest.raises(ParkFormatError):
        read_park(bytes(data))
