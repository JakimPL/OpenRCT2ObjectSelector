from dataclasses import dataclass
from typing import Final

from objectselector.errors import TruncatedDataError
from objectselector.formats.binary import ByteReader
from objectselector.formats.park.stream import (
    WIDE_INTEGER_SIZE,
    read_array_header,
    skip_array,
    skip_integers,
    skip_string,
)

FIRST_SUPPORTED_VERSION: Final = 55
LAST_SUPPORTED_VERSION: Final = 63
NO_SLOT: Final = 0xFFFF
COORDINATES_SIZE: Final = 12
MEASUREMENT_HEADER_INTEGERS: Final = 6
MEASUREMENT_ITEMS_FIELD: Final = 2
MEASUREMENT_VALUES_PER_ITEM: Final = 4


@dataclass(frozen=True)
class RideUsage:
    """The object slots the park's rides refer to."""

    rides: frozenset[int]
    stations: frozenset[int]
    music: frozenset[int]


@dataclass(frozen=True)
class RideSlots:
    ride: int
    station: int
    music: int


def skip_wide(reader: ByteReader, count: int) -> None:
    reader.skip(count * WIDE_INTEGER_SIZE)


def skip_measurement(reader: ByteReader) -> None:
    """Passes over a ride's recorded test run: six numbers, then four values per recorded moment."""
    if reader.read_uint32() == 0:
        return
    header = [reader.read_uint32() for _ in range(MEASUREMENT_HEADER_INTEGERS)]
    skip_integers(reader, header[MEASUREMENT_ITEMS_FIELD] * MEASUREMENT_VALUES_PER_ITEM)


def read_ride(reader: ByteReader) -> RideSlots:
    """Walks one ride as written by ``ParkFile::ReadWriteRidesChunk`` for the supported versions.

    Whole numbers of up to 32 bits take four bytes each, money amounts eight, map positions twelve, and arrays
    state their own length. The walk exists to reach three fields: the ride object right after the ride's
    number and type, the station style after the prices, and the music near the end.
    """
    skip_integers(reader, 2)
    ride = reader.read_uint32()
    skip_integers(reader, 4)
    skip_string(reader)
    skip_integers(reader, 1)
    skip_array(reader)
    station = reader.read_uint32()
    skip_integers(reader, 1)
    skip_array(reader)
    skip_array(reader)
    skip_integers(reader, 1)
    skip_array(reader)
    skip_integers(reader, 11)
    skip_array(reader)
    skip_integers(reader, 6)
    reader.skip(2 * COORDINATES_SIZE)
    skip_integers(reader, 7)
    reader.skip(COORDINATES_SIZE)
    skip_measurement(reader)
    skip_integers(reader, 12)
    reader.skip(COORDINATES_SIZE)
    skip_integers(reader, 19)
    skip_wide(reader, 1)
    skip_integers(reader, 2)
    skip_wide(reader, 1)
    skip_integers(reader, 2)
    skip_array(reader)
    skip_integers(reader, 1)
    skip_wide(reader, 1)
    skip_integers(reader, 6)
    skip_wide(reader, 2)
    skip_integers(reader, 16)
    skip_array(reader)
    skip_integers(reader, 7)
    music = reader.read_uint32()
    skip_integers(reader, 2)
    return RideSlots(ride=ride, station=station, music=music)


def used(slots: list[int]) -> frozenset[int]:
    return frozenset(slot for slot in slots if slot != NO_SLOT)


def read_ride_usage(data: bytes, version: int) -> RideUsage | None:
    """Reads which ride, station and music objects the rides use.

    Returns ``None`` when the answer cannot be trusted: the park was written by a version outside the supported
    range, or the walk does not end exactly where the ride list ends.
    """
    if not FIRST_SUPPORTED_VERSION <= version <= LAST_SUPPORTED_VERSION:
        return None
    reader = ByteReader(data)
    try:
        rides = [read_ride(reader) for _ in range(read_array_header(reader).count)]
    except TruncatedDataError:
        return None
    if reader.remaining:
        return None
    return RideUsage(
        rides=used([ride.ride for ride in rides]),
        stations=used([ride.station for ride in rides]),
        music=used([ride.music for ride in rides]),
    )
