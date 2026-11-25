from objectselector.catalog.details.model import RideDetails
from objectselector.catalog.record import ObjectRecord, ObjectView, ViewRole
from objectselector.objects.rides import RideCategory
from objectselector.objects.types import ObjectType
from objectselector.quality.metrics import ImageMetrics
from objectselector.quality.report import IssueCode, evaluate
from tests.fixtures.records import json_record

PREVIEW = (ObjectView(role=ViewRole.PREVIEW, number=1),)
GRAINY = ImageMetrics(
    opaque_pixels=900,
    distinct_colors=30,
    distinct_ramps=5,
    ramp_switch_rate=0.3,
    shade_roughness=3.0,
    speckle_rate=0.4,
    stray_pixel_rate=0.0,
    animated_color_rate=0.5,
    visible_views=1,
    view_count=1,
    identical_views=False,
)


def record_of(object_type: ObjectType, **changes: object) -> ObjectRecord:
    return json_record("x.parkobj", "a.thing", object_type).model_copy(update={"views": PREVIEW, **changes})


def ride(category: RideCategory | None, ride_types: tuple[str, ...], expected_images: int) -> RideDetails:
    return RideDetails(
        kind="ride",
        ride_types=ride_types,
        category=category,
        minimum_cars=1,
        maximum_cars=1,
        seats=2,
        sells=(),
        cars=(),
        expected_images=expected_images,
    )


def test_train_with_too_few_images_is_flagged() -> None:
    details = ride(RideCategory.ROLLER_COASTER, ("wooden_rc",), 500)
    record = record_of(ObjectType.RIDE, details=details, image_count=100)
    assert evaluate(record, None).issues == (IssueCode.MISSING_CAR_IMAGES,)
    assert evaluate(record.model_copy(update={"image_count": 500}), None).issues == ()


def test_stalls_and_flat_rides_may_store_fewer_images_than_they_declare() -> None:
    for category in (RideCategory.SHOP, RideCategory.GENTLE, RideCategory.THRILL):
        record = record_of(ObjectType.RIDE, details=ride(category, ("food_stall",), 35), image_count=7)
        assert evaluate(record, None).issues == ()


def test_ride_of_unknown_type_is_flagged() -> None:
    record = record_of(ObjectType.RIDE, details=ride(None, (), 3), image_count=3)
    assert evaluate(record, None).issues == (IssueCode.UNKNOWN_RIDE_TYPE,)


def test_missing_preview_is_flagged_for_types_that_have_one() -> None:
    assert evaluate(record_of(ObjectType.TERRAIN_SURFACE, views=()), None).issues == (IssueCode.NO_PREVIEW,)
    assert evaluate(record_of(ObjectType.SMALL_SCENERY, views=()), None).issues == ()


def test_stations_allow_rougher_shading_than_other_types() -> None:
    calm = GRAINY.model_copy(update={"animated_color_rate": 0.0})
    assert evaluate(record_of(ObjectType.STATION), calm).issues == ()
    assert evaluate(record_of(ObjectType.WALL), calm).issues == (IssueCode.NOISY,)


def test_water_pictures_are_color_tables_and_go_unjudged() -> None:
    assert evaluate(record_of(ObjectType.WATER), GRAINY).issues == ()
