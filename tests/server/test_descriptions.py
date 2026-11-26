from objectselector.catalog.details.model import FootpathDetails, RideDetails, SupportType
from objectselector.catalog.record import NO_TRAITS, ObjectRecord
from objectselector.objects.rides import RideCategory
from objectselector.objects.types import ObjectType
from objectselector.server.descriptions import describe
from tests.fixtures.records import json_record


def ride_record(details: RideDetails) -> ObjectRecord:
    return json_record("ride.parkobj", "a.ride.thing", ObjectType.RIDE).model_copy(update={"details": details})


def ride(
    category: RideCategory, ride_type: str, *, cars: tuple[int, int], seats: int, sells: tuple[str, ...]
) -> RideDetails:
    return RideDetails(
        kind="ride",
        ride_types=(ride_type,),
        category=category,
        minimum_cars=cars[0],
        maximum_cars=cars[1],
        seats=seats,
        sells=sells,
        cars=(),
        expected_images=3,
    )


def test_ride_description_names_its_type_and_train() -> None:
    details = ride(RideCategory.ROLLER_COASTER, "wooden_rc", cars=(2, 7), seats=4, sells=())
    assert describe(ObjectType.RIDE, ride_record(details)) == (
        "Wooden Roller Coaster · 2 to 7 cars per train · 4 seats per car"
    )


def test_single_seat_is_written_in_the_singular() -> None:
    details = ride(RideCategory.GENTLE, "car_ride", cars=(1, 1), seats=1, sells=())
    assert describe(ObjectType.RIDE, ride_record(details)) == "Car Ride · 1 seat per car"


def test_stall_description_names_what_it_sells() -> None:
    details = ride(RideCategory.SHOP, "food_stall", cars=(1, 1), seats=0, sells=("ice_cream", "burger"))
    assert describe(ObjectType.RIDE, ride_record(details)) == "Food Stall · sells ice cream, burger"


def test_path_description_lists_its_facts() -> None:
    details = FootpathDetails(kind="footpath", is_queue=True, editor_only=True, support_type=SupportType.POLE)
    record = json_record("p.parkobj", "a.footpath_surface.p", ObjectType.FOOTPATH_SURFACE).model_copy(
        update={"details": details}
    )
    assert describe(ObjectType.FOOTPATH_SURFACE, record) == (
        "Footpath surface · queue line · pole supports · scenario editor only"
    )


def test_scenery_description_keeps_its_traits() -> None:
    traits = NO_TRAITS.model_copy(update={"height": 12, "tile_count": 4, "has_primary_colour": True})
    record = json_record("s.parkobj", "a.scenery_large.s", ObjectType.LARGE_SCENERY).model_copy(
        update={"traits": traits}
    )
    assert describe(ObjectType.LARGE_SCENERY, record) == (
        "Large scenery · 4 tiles · 12 units tall · recolorable in 1 places"
    )
