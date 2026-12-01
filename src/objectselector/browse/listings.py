from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from objectselector.catalog.details.model import RideDetails
from objectselector.catalog.record import ObjectRecord
from objectselector.objects.rides import RideCategory
from objectselector.objects.types import ObjectType


class Listing(StrEnum):
    """One entry of the editor's list of object kinds; shops and stalls are listed apart from other rides."""

    SMALL_SCENERY = "scenery_small"
    LARGE_SCENERY = "scenery_large"
    WALL = "scenery_wall"
    BANNER = "footpath_banner"
    RIDE = "ride"
    SHOP = "shop"
    FOOTPATH = "footpath_legacy"
    FOOTPATH_SURFACE = "footpath_surface"
    FOOTPATH_RAILINGS = "footpath_railings"
    PATH_ADDITION = "footpath_item"
    TERRAIN_SURFACE = "terrain_surface"
    TERRAIN_EDGE = "terrain_edge"
    WATER = "water"
    PARK_ENTRANCE = "park_entrance"
    STATION = "station"
    MUSIC = "music"


class ListingGroup(StrEnum):
    SCENERY = "scenery"
    RIDES = "rides"
    PATHS = "paths"
    LAND = "land"
    PARK = "park"


@dataclass(frozen=True)
class ListingRule:
    """Where a listing sits in the editor and which objects it holds.

    ``themeable`` marks kinds that scenery groups can list, so their objects can follow a theme.
    """

    listing: Listing
    group: ListingGroup
    object_type: ObjectType
    themeable: bool


LISTING_RULES: Final[tuple[ListingRule, ...]] = (
    ListingRule(Listing.SMALL_SCENERY, ListingGroup.SCENERY, ObjectType.SMALL_SCENERY, True),
    ListingRule(Listing.LARGE_SCENERY, ListingGroup.SCENERY, ObjectType.LARGE_SCENERY, True),
    ListingRule(Listing.WALL, ListingGroup.SCENERY, ObjectType.WALL, True),
    ListingRule(Listing.BANNER, ListingGroup.SCENERY, ObjectType.BANNER, True),
    ListingRule(Listing.RIDE, ListingGroup.RIDES, ObjectType.RIDE, False),
    ListingRule(Listing.SHOP, ListingGroup.RIDES, ObjectType.RIDE, False),
    ListingRule(Listing.FOOTPATH, ListingGroup.PATHS, ObjectType.FOOTPATH, False),
    ListingRule(Listing.FOOTPATH_SURFACE, ListingGroup.PATHS, ObjectType.FOOTPATH_SURFACE, False),
    ListingRule(Listing.FOOTPATH_RAILINGS, ListingGroup.PATHS, ObjectType.FOOTPATH_RAILINGS, False),
    ListingRule(Listing.PATH_ADDITION, ListingGroup.PATHS, ObjectType.PATH_ADDITION, True),
    ListingRule(Listing.TERRAIN_SURFACE, ListingGroup.LAND, ObjectType.TERRAIN_SURFACE, False),
    ListingRule(Listing.TERRAIN_EDGE, ListingGroup.LAND, ObjectType.TERRAIN_EDGE, False),
    ListingRule(Listing.WATER, ListingGroup.LAND, ObjectType.WATER, False),
    ListingRule(Listing.PARK_ENTRANCE, ListingGroup.PARK, ObjectType.PARK_ENTRANCE, False),
    ListingRule(Listing.STATION, ListingGroup.PARK, ObjectType.STATION, False),
    ListingRule(Listing.MUSIC, ListingGroup.PARK, ObjectType.MUSIC, False),
)
RULES_BY_LISTING: Final[dict[Listing, ListingRule]] = {rule.listing: rule for rule in LISTING_RULES}
LISTINGS_BY_TYPE: Final[dict[ObjectType, Listing]] = {
    rule.object_type: rule.listing for rule in LISTING_RULES if rule.listing != Listing.SHOP
}


def is_shop(record: ObjectRecord) -> bool:
    details = record.details
    return isinstance(details, RideDetails) and details.category == RideCategory.SHOP


def listing_of(object_type: ObjectType, record: ObjectRecord) -> Listing | None:
    """The listing an object appears under; kinds the editor leaves alone, such as sounds, have none."""
    if object_type == ObjectType.RIDE and is_shop(record):
        return Listing.SHOP
    return LISTINGS_BY_TYPE.get(object_type)


def is_themeable(object_type: ObjectType, record: ObjectRecord) -> bool:
    """Whether a theme can hold the object: the kinds the game's scenery window shows in its tabs."""
    listing = listing_of(object_type, record)
    return listing is not None and RULES_BY_LISTING[listing].themeable
