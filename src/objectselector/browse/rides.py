from collections import Counter
from dataclasses import dataclass

from objectselector.browse.listings import is_shop
from objectselector.browse.view import CatalogView
from objectselector.catalog.details.model import RideDetails
from objectselector.objects.rides import RideCategory, RideType, ride_type_by_identifier


@dataclass(frozen=True)
class RideCounts:
    """How many rides the catalog holds per category and ride type, and how many stalls sell each item."""

    categories: dict[RideCategory, int]
    ride_types: dict[RideType, int]
    shop_items: dict[str, int]


def count_rides(view: CatalogView) -> RideCounts:
    """Counts rides by the ride type the game files them under; stalls are counted by what they sell."""
    categories: Counter[RideCategory] = Counter()
    ride_types: Counter[RideType] = Counter()
    shop_items: Counter[str] = Counter()
    for entry in view.objects.values():
        details = entry.record.details
        if not isinstance(details, RideDetails):
            continue
        if is_shop(entry.record):
            shop_items.update(details.sells)
            continue
        if details.category is not None:
            categories[details.category] += 1
        ride_type = ride_type_by_identifier(details.ride_types[0]) if details.ride_types else None
        if ride_type is not None:
            ride_types[ride_type] += 1
    return RideCounts(categories=dict(categories), ride_types=dict(ride_types), shop_items=dict(shop_items))
