from pydantic import JsonValue

from objectselector.catalog.details.model import CarSprites
from objectselector.catalog.details.rides import json_ride, legacy_ride
from objectselector.formats.dat.reader import read_legacy_object
from objectselector.objects.rides import RideCategory
from tests.builders import dat_file, descriptor_bytes, image_table, string_table

RIDE_TYPE = 0
EMPTY_LISTS = bytes(5)


def ride_file(header: bytes) -> bytes:
    """A DAT ride made of a header, three texts, no preset colors, no loading positions and no images."""
    texts = string_table({0: "Ride"}) * 3
    return dat_file(descriptor_bytes(RIDE_TYPE, "RIDE", 1), header + texts + EMPTY_LISTS + image_table([]))


def test_legacy_coaster_details(coaster_header: bytes) -> None:
    details = legacy_ride(read_legacy_object(ride_file(coaster_header)))
    assert details.ride_types == ("wooden_rc",)
    assert details.category == RideCategory.ROLLER_COASTER
    assert (details.minimum_cars, details.maximum_cars, details.seats) == (2, 7, 4)
    assert details.cars == (CarSprites(first_image=3, rotation_frames=4, frames_per_rotation=1),)
    assert details.expected_images == 3 + 4 * 2


def test_legacy_stall_details(stall_header: bytes) -> None:
    details = legacy_ride(read_legacy_object(ride_file(stall_header)))
    assert (details.ride_types, details.category, details.sells) == (("food_stall",), RideCategory.SHOP, ("burger",))


def test_json_ride_reads_cars_given_as_one_object_or_a_list() -> None:
    car: dict[str, JsonValue] = {"numSeats": 2, "numSeatRows": 1, "spriteGroups": {"slopeFlat": 16, "slopes25": 4}}
    lead: dict[str, JsonValue] = {"numSeats": 0, "frames": {"flat": True}, "hasVehicleAnimation": True}
    single = json_ride({"type": "wooden_rc", "cars": car, "maxCarsPerTrain": 6})
    train = json_ride({"type": ["corkscrew_rc", "unknown"], "cars": [lead, car], "defaultCar": 1})
    assert single.cars == (CarSprites(first_image=3, rotation_frames=16, frames_per_rotation=1),)
    assert single.expected_images == 3 + (16 + 4 * 2) * 2
    assert (single.minimum_cars, single.maximum_cars) == (1, 6)
    assert train.ride_types == ("corkscrew_rc",)
    assert train.seats == 2
    assert train.cars[0] == CarSprites(first_image=3, rotation_frames=32, frames_per_rotation=4)
    assert train.cars[1].first_image == 3 + 32 * 4


def test_json_stall_gets_one_four_sided_car_and_its_wares() -> None:
    details = json_ride({"type": "food_stall", "sells": "burger"})
    assert details.sells == ("burger",)
    assert details.cars == (CarSprites(first_image=3, rotation_frames=4, frames_per_rotation=1),)
    assert details.expected_images == 7


def test_json_ride_of_unknown_type_has_no_category() -> None:
    details = json_ride({"type": "teleporter"})
    assert (details.ride_types, details.category, details.cars) == ((), None, ())
