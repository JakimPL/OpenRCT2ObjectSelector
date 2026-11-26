import struct
from pathlib import Path

import numpy as np
import pytest

from objectselector.errors import UnknownObjectTypeError, UnsupportedObjectError
from objectselector.formats.dat.descriptor import LegacyDescriptor
from objectselector.formats.dat.reader import (
    LARGE_SCENERY_HAS_3D_TEXT,
    LARGE_SCENERY_TEXT_SIZE,
    SMALL_SCENERY_HAS_FRAME_OFFSETS,
    read_legacy_descriptor,
    read_legacy_file,
    read_legacy_object,
)
from objectselector.objects.types import ObjectType
from tests.builders import RawImage, dat_file, descriptor_bytes, raw_image_table, string_table

GROUP = descriptor_bytes(0x07, "SCGTREES", 0x1234)
EMPTY_GROUP = b"\xff" * 16
IMAGE = RawImage(width=2, height=2, pixels=bytes([0, 10, 20, 30]), x_offset=-1, y_offset=-2)


def small_scenery_body(*, flags: int, extras: bytes) -> bytes:
    header = bytearray(0x1C)
    header[6:10] = struct.pack("<I", flags)
    header[10] = 72
    return bytes(header) + string_table({1: "Tall Tree", 0: "Tall tree"}) + GROUP + extras + raw_image_table([IMAGE])


def test_small_scenery_reads_texts_group_and_images() -> None:
    data = dat_file(descriptor_bytes(0x01, "TREE1", 7), small_scenery_body(flags=0, extras=b""))
    legacy = read_legacy_object(data)
    assert legacy.object_type == ObjectType.SMALL_SCENERY
    assert legacy.name == "Tall Tree"
    assert legacy.header.height == 72
    assert legacy.scenery_group is not None and legacy.scenery_group.identifier == "SCGTREES"
    sprite = legacy.images.sprite(0)
    assert sprite.x_offset == -1 and sprite.y_offset == -2
    np.testing.assert_array_equal(sprite.pixels, [[0, 10], [20, 30]])


def test_small_scenery_skips_frame_offsets() -> None:
    body = small_scenery_body(flags=SMALL_SCENERY_HAS_FRAME_OFFSETS, extras=bytes([4, 1, 2, 3, 0xFF]))
    legacy = read_legacy_object(dat_file(descriptor_bytes(0x01, "ANIM", 0), body))
    assert len(legacy.images) == 1


def test_large_scenery_reads_tiles_after_text() -> None:
    header = bytearray(0x16)
    header[7] = LARGE_SCENERY_HAS_3D_TEXT
    tiles = struct.pack("<hhhBH", 0, 0, 0, 32, 0) + struct.pack("<hhhBH", 32, 0, 0, 16, 0) + b"\xff\xff"
    body = bytes(header) + string_table({0: "Castle"}) + EMPTY_GROUP + bytes(LARGE_SCENERY_TEXT_SIZE) + tiles
    legacy = read_legacy_object(dat_file(descriptor_bytes(0x02, "CASTLE", 0), body + raw_image_table([IMAGE])))
    assert [(tile.x, tile.clearance) for tile in legacy.tiles] == [(0, 32), (32, 16)]
    assert legacy.scenery_group is None


def test_scenery_group_lists_members() -> None:
    members = descriptor_bytes(0x01, "TREE1", 1) + descriptor_bytes(0x01, "TREE2", 2) + b"\xff"
    body = bytes(0x10E) + string_table({0: "Trees"}) + members + raw_image_table([])
    legacy = read_legacy_object(dat_file(descriptor_bytes(0x07, "SCGTREES", 0), body))
    assert [item.identifier for item in legacy.group_items] == ["TREE1", "TREE2"]


def test_ride_skips_colours_and_loading_positions() -> None:
    colours = bytes([2]) + bytes(6)
    loading = bytes([1, 9]) + bytes([0]) + bytes([255]) + struct.pack("<H", 2) + bytes(2) + bytes([0])
    texts = string_table({0: "Coaster"}) + string_table({0: "Fast"}) + string_table({})
    body = bytes(0x1C2) + texts + colours + loading + raw_image_table([IMAGE, IMAGE])
    legacy = read_legacy_object(dat_file(descriptor_bytes(0x00, "COASTER", 0), body))
    assert legacy.name == "Coaster"
    assert len(legacy.images) == 2


def test_ride_with_all_colours_marker() -> None:
    texts = string_table({0: "Coaster"}) * 3
    body = bytes(0x1C2) + texts + bytes([255]) + bytes(32 * 3) + bytes(4) + raw_image_table([IMAGE])
    assert len(read_legacy_object(dat_file(descriptor_bytes(0x00, "COASTER", 0), body)).images) == 1


@pytest.mark.parametrize(
    ("type_code", "header_size", "has_group"),
    [
        (0x03, 0x0E, True),
        (0x04, 0x0C, True),
        (0x05, 0x0E, False),
        (0x06, 0x0E, True),
        (0x08, 0x08, False),
        (0x09, 0x10, False),
    ],
)
def test_simple_types_read_their_images(type_code: int, header_size: int, has_group: bool) -> None:
    body = bytes(header_size) + string_table({0: "Thing"}) + (GROUP if has_group else b"") + raw_image_table([IMAGE])
    legacy = read_legacy_object(dat_file(descriptor_bytes(type_code, "THING", 0), body))
    assert legacy.name == "Thing"
    assert len(legacy.images) == 1


def test_scenario_text_is_unsupported() -> None:
    with pytest.raises(UnsupportedObjectError):
        read_legacy_object(dat_file(descriptor_bytes(0x0A, "SCENARIO", 0), b""))


def test_unknown_type_raises() -> None:
    with pytest.raises(UnknownObjectTypeError):
        read_legacy_object(dat_file(descriptor_bytes(0x0C, "ODD", 0), b""))


def test_reads_from_files(tmp_path: Path) -> None:
    path = tmp_path / "TREE1.DAT"
    path.write_bytes(dat_file(descriptor_bytes(0x81, "TREE1", 7), small_scenery_body(flags=0, extras=b"")))
    assert read_legacy_descriptor(path) == LegacyDescriptor(flags=0x81, name="TREE1   ", checksum=7)
    assert read_legacy_file(path).descriptor.source_game == 8


@pytest.mark.parametrize(
    ("flags", "original"), [(0x15, True), (0x25, True), (0x85, True), (0x05, False), (0x45, False)]
)
def test_objects_of_the_original_games_are_told_apart(flags: int, original: bool) -> None:
    assert LegacyDescriptor(flags=flags, name="PATH", checksum=0).from_original_game == original


def test_descriptor_round_trips_to_bytes() -> None:
    descriptor = LegacyDescriptor(flags=0x01, name="TREE1", checksum=9)
    assert descriptor.to_bytes() == descriptor_bytes(0x01, "TREE1", 9)
    assert not descriptor.is_empty
