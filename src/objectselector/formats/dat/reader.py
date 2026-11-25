from dataclasses import dataclass
from pathlib import Path
from typing import Final

from objectselector.formats.binary import ByteReader
from objectselector.formats.dat.descriptor import DESCRIPTOR_SIZE, LegacyDescriptor, read_descriptor
from objectselector.formats.dat.encoding import decode_chunk
from objectselector.formats.dat.layout import FieldLocation, LegacyLayout, layout_for
from objectselector.formats.dat.strings import StringTable, preferred_text, read_string_table
from objectselector.graphics.gx import GxArchive, read_image_table
from objectselector.objects.types import ObjectType

SMALL_SCENERY_HAS_FRAME_OFFSETS: Final = 1 << 15
LARGE_SCENERY_HAS_3D_TEXT: Final = 1 << 2
LARGE_SCENERY_TEXT_SIZE: Final = 0x40E
LARGE_SCENERY_TILE_SIZE: Final = 9
LIST_END: Final = 0xFF
TILE_LIST_END: Final = 0xFFFF
RIDE_CAR_TYPES: Final = 4
RIDE_ALL_COLOURS_MARKER: Final = 255
RIDE_PRESET_COLOUR_COUNT: Final = 32
RIDE_COLOUR_SIZE: Final = 3
RIDE_LONG_LOADING_MARKER: Final = 255


@dataclass(frozen=True)
class LargeSceneryTile:
    x: int
    y: int
    z: int
    clearance: int


@dataclass(frozen=True)
class LegacyHeader:
    """The fixed header of a DAT object, with the scenery flags and height already picked out of it."""

    flags: int
    height: int | None
    raw: bytes


@dataclass(frozen=True)
class LegacyObject:
    """A decoded DAT object: its identity, texts, type-specific facts and image table."""

    descriptor: LegacyDescriptor
    strings: tuple[StringTable, ...]
    header: LegacyHeader
    scenery_group: LegacyDescriptor | None
    group_items: tuple[LegacyDescriptor, ...]
    tiles: tuple[LargeSceneryTile, ...]
    images: GxArchive

    @property
    def object_type(self) -> ObjectType:
        return self.descriptor.object_type

    @property
    def name(self) -> str | None:
        return preferred_text(self.strings[0]) if self.strings else None


@dataclass
class TrailingParts:
    scenery_group: LegacyDescriptor | None = None
    group_items: tuple[LegacyDescriptor, ...] = ()
    tiles: tuple[LargeSceneryTile, ...] = ()


def read_legacy_descriptor(path: Path) -> LegacyDescriptor:
    with path.open("rb") as file:
        return read_descriptor(ByteReader(file.read(DESCRIPTOR_SIZE)))


def read_legacy_file(path: Path) -> LegacyObject:
    return read_legacy_object(path.read_bytes())


def read_legacy_object(data: bytes) -> LegacyObject:
    reader = ByteReader(data)
    descriptor = read_descriptor(reader)
    encoding = reader.read_uint8()
    length = reader.read_uint32()
    body = decode_chunk(encoding, reader.read_bytes(min(length, reader.remaining)))
    return parse_body(descriptor, body)


def parse_body(descriptor: LegacyDescriptor, body: bytes) -> LegacyObject:
    layout = layout_for(descriptor.object_type)
    header = ByteReader(body)
    header.require(layout.header_size)
    flags = read_field(body, layout.flags)
    height = read_field(body, layout.height) if layout.height is not None else None
    reader = ByteReader(body, position=layout.header_size)
    strings = tuple(read_string_table(reader) for _ in range(layout.string_table_count))
    trailing = read_trailing_parts(reader, descriptor.object_type, layout, flags)
    return LegacyObject(
        descriptor=descriptor,
        strings=strings,
        header=LegacyHeader(flags=flags, height=height, raw=body[: layout.header_size]),
        scenery_group=trailing.scenery_group,
        group_items=trailing.group_items,
        tiles=trailing.tiles,
        images=read_image_table(reader),
    )


def read_field(body: bytes, location: FieldLocation | None) -> int:
    if location is None:
        return 0
    return int.from_bytes(body[location.offset : location.offset + location.size], "little")


def read_trailing_parts(reader: ByteReader, object_type: ObjectType, layout: LegacyLayout, flags: int) -> TrailingParts:
    """Reads the type-specific data between the string tables and the image table."""
    parts = TrailingParts()
    if layout.has_scenery_group:
        parts.scenery_group = optional_descriptor(read_descriptor(reader))
    match object_type:
        case ObjectType.SMALL_SCENERY if flags & SMALL_SCENERY_HAS_FRAME_OFFSETS:
            skip_frame_offsets(reader)
        case ObjectType.LARGE_SCENERY:
            if flags & LARGE_SCENERY_HAS_3D_TEXT:
                reader.skip(LARGE_SCENERY_TEXT_SIZE)
            parts.tiles = read_tiles(reader)
        case ObjectType.SCENERY_GROUP:
            parts.group_items = read_group_items(reader)
        case ObjectType.RIDE:
            skip_ride_extras(reader)
        case _:
            pass
    return parts


def optional_descriptor(descriptor: LegacyDescriptor) -> LegacyDescriptor | None:
    if descriptor.is_empty or not descriptor.identifier:
        return None
    return descriptor


def skip_frame_offsets(reader: ByteReader) -> None:
    reader.skip(1)
    while reader.read_uint8() != LIST_END:
        pass


def read_tiles(reader: ByteReader) -> tuple[LargeSceneryTile, ...]:
    tiles: list[LargeSceneryTile] = []
    while reader.peek_uint16() != TILE_LIST_END:
        x = reader.read_int16()
        y = reader.read_int16()
        z = reader.read_int16()
        clearance = reader.read_uint8()
        reader.skip(2)
        tiles.append(LargeSceneryTile(x=x, y=y, z=z, clearance=clearance))
    reader.skip(2)
    return tuple(tiles)


def read_group_items(reader: ByteReader) -> tuple[LegacyDescriptor, ...]:
    items: list[LegacyDescriptor] = []
    while reader.peek_uint8() != LIST_END:
        items.append(read_descriptor(reader))
    reader.skip(1)
    return tuple(items)


def skip_ride_extras(reader: ByteReader) -> None:
    """Skips preset vehicle colours and guest loading positions; every car's block takes its counted length."""
    colour_count = reader.read_uint8()
    if colour_count == RIDE_ALL_COLOURS_MARKER:
        colour_count = RIDE_PRESET_COLOUR_COUNT
    reader.skip(colour_count * RIDE_COLOUR_SIZE)
    for _ in range(RIDE_CAR_TYPES):
        position_count = reader.read_uint8()
        if position_count == RIDE_LONG_LOADING_MARKER:
            position_count = reader.read_uint16()
        reader.skip(position_count)
