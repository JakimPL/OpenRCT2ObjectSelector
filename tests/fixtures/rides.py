import pytest

RIDE_HEADER_SIZE = 0x1C2
CARS_OFFSET = 0x1A
CAR_SIZE = 0x65
WOODEN_COASTER = 52
FOOD_STALL = 28
BURGER = 6
NO_VALUE = 0xFF


def car_entry(*, seats: int, sprite_flags: int, flags: int, seating_rows: int) -> bytes:
    """One 0x65-byte car entry of a DAT ride header with the fields the selector reads."""
    car = bytearray(CAR_SIZE)
    car[11] = seats
    car[12:14] = sprite_flags.to_bytes(2, "little")
    car[18:22] = flags.to_bytes(4, "little")
    car[84] = seating_rows
    return bytes(car)


def ride_header(ride_type: int, *, cars: list[bytes], shop_item: int) -> bytes:
    header = bytearray(RIDE_HEADER_SIZE)
    header[0x0C:0x0F] = bytes([ride_type, NO_VALUE, NO_VALUE])
    header[0x0F:0x11] = bytes([2, 7])
    for index, car in enumerate(cars):
        start = CARS_OFFSET + index * CAR_SIZE
        header[start : start + CAR_SIZE] = car
    header[0x1C0:0x1C2] = bytes([shop_item, NO_VALUE])
    return bytes(header)


@pytest.fixture
def coaster_header() -> bytes:
    """A wooden coaster train: one car with flat sprites in four rotations, four paired seats, one row of riders."""
    car = car_entry(seats=0x80 | 4, sprite_flags=1 | 1 << 15, flags=0, seating_rows=1)
    return ride_header(WOODEN_COASTER, cars=[car], shop_item=NO_VALUE)


@pytest.fixture
def stall_header() -> bytes:
    """A burger stall, declared like the original ones: a car with a full turn of flat sprites."""
    car = car_entry(seats=0, sprite_flags=1, flags=1 << 18, seating_rows=0)
    return ride_header(FOOD_STALL, cars=[car], shop_item=BURGER)
