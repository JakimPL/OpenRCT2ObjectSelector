import struct

INTEGER = struct.Struct("<I")
NO_SLOT = 0xFFFF
ELEMENT_SIZE = 16


def integers(*values: int) -> bytes:
    return b"".join(INTEGER.pack(value) for value in values)


def array(elements: list[bytes]) -> bytes:
    """An array as the park stream frames it: count, shared element size, then the elements."""
    size = len(elements[0]) if elements else 0
    return integers(len(elements), size) + b"".join(elements)


def element(kind: int, fields: dict[int, int], *, flags: int = 0) -> bytes:
    """One 16-byte tile element of a kind, with single bytes set at the given offsets."""
    data = bytearray(ELEMENT_SIZE)
    data[0] = kind << 2
    data[1] = flags
    for offset, value in fields.items():
        data[offset] = value
    return bytes(data)


def word(offset: int, value: int) -> dict[int, int]:
    return {offset: value & 0xFF, offset + 1: value >> 8}


def tiles_chunk(elements: list[bytes]) -> bytes:
    return integers(4, 4, len(elements)) + b"".join(elements)


def banner(number: int, slot: int, text: str) -> bytes:
    return integers(number, slot, 0) + text.encode() + b"\x00" + integers(0, NO_SLOT, 0, 10, 20)


def banners_chunk(banners: list[bytes]) -> bytes:
    return integers(len(banners)) + b"".join(banners)


def ride(number: int, *, ride_slot: int, station_slot: int, music_slot: int, name: str, measured_moments: int) -> bytes:
    """One ride in the layout of park versions 55 to 63, with zeros everywhere the selector does not look."""
    measurement = integers(1, 0, 0, measured_moments, 0, 0, 0) + integers(*[0] * 4 * measured_moments)
    parts = [
        integers(number, 0, ride_slot, 0, 0, 0, 0),
        name.encode() + b"\x00",
        integers(0),
        array([bytes(8)] * 2),
        integers(station_slot, 0),
        array([bytes(12)] * 4),
        array([bytes(12)] * 255),
        integers(1),
        array([bytes(72)] * 255),
        integers(*[0] * 11),
        array([integers(NO_SLOT)] * 255),
        integers(*[0] * 6),
        bytes(24),
        integers(*[0] * 7),
        bytes(12),
        measurement if measured_moments else integers(0),
        integers(*[0] * 12),
        bytes(12),
        integers(*[0] * 19),
        bytes(8),
        integers(0, 0),
        bytes(8),
        integers(0, 0),
        array([integers(0)] * 10),
        integers(0),
        bytes(8),
        integers(*[0] * 6),
        bytes(16),
        integers(*[0] * 16),
        array([integers(0)] * 8),
        integers(*[0] * 7),
        integers(music_slot, 0, 0),
    ]
    return b"".join(parts)


def rides_chunk(rides: list[bytes]) -> bytes:
    sizes = {len(item) for item in rides}
    size = sizes.pop() if len(sizes) == 1 else 0
    return integers(len(rides), size) + b"".join(rides)
