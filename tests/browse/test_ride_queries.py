import pytest

from objectselector.browse.listings import Listing, listing_of
from objectselector.browse.queries import (
    NO_RIDE_FILTER,
    ObjectQuery,
    ObjectSort,
    RideFilter,
    StatusFilter,
    ThemeFilter,
    find_objects,
)
from objectselector.browse.rides import count_rides
from objectselector.browse.states import compute_state
from objectselector.browse.view import CatalogView
from objectselector.catalog.details.model import RideDetails
from objectselector.objects.rides import RIDE_TYPES_BY_IDENTIFIER, RideCategory
from objectselector.objects.types import ObjectType
from tests.browse.conftest import entry

WOODEN = "json:a.ride.wooden"
STEEL = "json:a.ride.steel"
TRAIN = "json:a.ride.train"
BURGERS = "json:a.ride.burgers"
DRINKS = "json:a.ride.drinks"
UNSORTED = "json:a.ride.coaster"


def ride(category: RideCategory, ride_type: str, sells: tuple[str, ...]) -> RideDetails:
    return RideDetails(
        kind="ride",
        ride_types=(ride_type,),
        category=category,
        minimum_cars=1,
        maximum_cars=1,
        seats=2,
        sells=sells,
        cars=(),
        expected_images=3,
    )


@pytest.fixture
def rides(view: CatalogView) -> CatalogView:
    """The shared view plus two coasters, a train and two stalls; its own ride keeps no ride facts."""
    facts = {
        "wooden": ride(RideCategory.ROLLER_COASTER, "wooden_rc", ()),
        "steel": ride(RideCategory.ROLLER_COASTER, "corkscrew_rc", ()),
        "train": ride(RideCategory.TRANSPORT, "miniature_railway", ()),
        "burgers": ride(RideCategory.SHOP, "food_stall", ("burger",)),
        "drinks": ride(RideCategory.SHOP, "drink_stall", ("drink", "lemonade")),
    }
    for name, details in facts.items():
        item = entry(f"{name}.parkobj", f"a.ride.{name}", ObjectType.RIDE, set_key=f"a.ride.{name}", themes=[])
        item.record = item.record.model_copy(update={"details": details})
        view.objects[item.key] = item
        view.sets[item.key] = [item.key]
        view.records[item.path] = item.record
    return view


def query(listing: Listing, rides: RideFilter) -> ObjectQuery:
    return ObjectQuery(
        listing=listing,
        text="",
        by_set=True,
        status=StatusFilter.ALL,
        theme=ThemeFilter.ALL,
        problem=None,
        sort=ObjectSort.NAME,
        rides=rides,
    )


def test_stalls_are_listed_apart_from_rides(rides: CatalogView) -> None:
    state = compute_state(rides, {}, {})
    assert find_objects(rides, state, query(Listing.SHOP, NO_RIDE_FILTER)) == [BURGERS, DRINKS]
    assert find_objects(rides, state, query(Listing.RIDE, NO_RIDE_FILTER)) == [UNSORTED, STEEL, TRAIN, WOODEN]
    assert listing_of(ObjectType.AUDIO, rides.objects[WOODEN].record) is None


def test_ride_filters_narrow_by_category_type_and_wares(rides: CatalogView) -> None:
    state = compute_state(rides, {}, {})
    coasters = NO_RIDE_FILTER.model_copy(update={"category": RideCategory.ROLLER_COASTER})
    wooden = NO_RIDE_FILTER.model_copy(update={"ride_type": "wooden_rc"})
    lemonade = NO_RIDE_FILTER.model_copy(update={"sells": "lemonade"})
    assert find_objects(rides, state, query(Listing.RIDE, coasters)) == [STEEL, WOODEN]
    assert find_objects(rides, state, query(Listing.RIDE, wooden)) == [WOODEN]
    assert find_objects(rides, state, query(Listing.SHOP, lemonade)) == [DRINKS]


def test_grouping_orders_rides_by_type_name_with_unknown_types_last(rides: CatalogView) -> None:
    state = compute_state(rides, {}, {})
    grouped = NO_RIDE_FILTER.model_copy(update={"group_by_ride_type": True})
    assert find_objects(rides, state, query(Listing.RIDE, grouped)) == [STEEL, TRAIN, WOODEN, UNSORTED]


def test_ride_counts_cover_rides_and_stall_wares(rides: CatalogView) -> None:
    counts = count_rides(rides)
    assert counts.categories == {RideCategory.ROLLER_COASTER: 2, RideCategory.TRANSPORT: 1}
    assert counts.ride_types[RIDE_TYPES_BY_IDENTIFIER["wooden_rc"]] == 1
    assert len(counts.ride_types) == 3
    assert counts.shop_items == {"burger": 1, "drink": 1, "lemonade": 1}
