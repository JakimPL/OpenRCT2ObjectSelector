from objectselector.formats.dat.ride import read_legacy_ride
from objectselector.objects.cars import CarFlag


def test_ride_header_gives_types_train_size_and_cars(coaster_header: bytes) -> None:
    ride = read_legacy_ride(coaster_header)
    assert ride.ride_types == (52,)
    assert (ride.minimum_cars, ride.maximum_cars, ride.default_car) == (2, 7, 0)
    assert ride.shop_items == ()
    assert len(ride.cars) == 4
    first = ride.cars[0]
    assert (first.seats, first.seating_rows, first.group_frames) == (4, 1, {"slopeFlat": 4})
    assert not ride.cars[1].has_images


def test_stall_header_gives_what_it_sells_and_a_spinning_car(stall_header: bytes) -> None:
    ride = read_legacy_ride(stall_header)
    assert ride.shop_items == (6,)
    assert ride.cars[0].flags == CarFlag.SPINNING
    assert ride.cars[0].spinning_frames == 8
