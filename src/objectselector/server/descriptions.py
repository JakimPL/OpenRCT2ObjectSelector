from typing import Final

from objectselector import messages
from objectselector.catalog.details.model import FootpathDetails, ObjectDetails, RideDetails, SupportType
from objectselector.catalog.record import ObjectRecord, ObjectTraits
from objectselector.objects.rides import RideCategory, ride_type_by_identifier
from objectselector.objects.types import ObjectType

SEPARATOR: Final = " · "
SUPPORT_NAMES: Final[dict[SupportType, str]] = {
    SupportType.POLE: messages.DESCRIPTION_POLE_SUPPORTS,
    SupportType.BOX: messages.DESCRIPTION_BOX_SUPPORTS,
}


def item_name(identifier: str) -> str:
    """Turns a game identifier such as ``ice_cream`` into words."""
    return identifier.replace("_", " ")


def ride_type_names(details: RideDetails) -> list[str]:
    types = [ride_type_by_identifier(identifier) for identifier in details.ride_types]
    return [ride_type.name for ride_type in types if ride_type is not None]


def train_facts(details: RideDetails) -> list[str]:
    facts: list[str] = []
    if details.maximum_cars > details.minimum_cars:
        facts.append(messages.DESCRIPTION_CAR_RANGE.format(minimum=details.minimum_cars, maximum=details.maximum_cars))
    elif details.maximum_cars > 1:
        facts.append(messages.DESCRIPTION_CARS.format(count=details.maximum_cars))
    if details.seats == 1:
        facts.append(messages.DESCRIPTION_ONE_SEAT)
    elif details.seats:
        facts.append(messages.DESCRIPTION_SEATS.format(count=details.seats))
    return facts


def ride_facts(details: RideDetails) -> list[str]:
    names = ride_type_names(details) or [messages.OBJECT_TYPE_NAMES[ObjectType.RIDE]]
    if details.category == RideCategory.SHOP:
        sold = ", ".join(item_name(item) for item in details.sells)
        return names + ([messages.DESCRIPTION_SELLS.format(items=sold)] if sold else [])
    return names + train_facts(details)


def footpath_facts(details: FootpathDetails) -> list[str]:
    facts: list[str] = []
    if details.is_queue:
        facts.append(messages.DESCRIPTION_QUEUE)
    if details.support_type is not None:
        facts.append(SUPPORT_NAMES[details.support_type])
    if details.editor_only:
        facts.append(messages.DESCRIPTION_EDITOR_ONLY)
    return facts


def caption(record: ObjectRecord) -> str | None:
    """The one fact worth showing on a card: what a stall sells, a ride's type, or that a path is a queue."""
    details = record.details
    if isinstance(details, RideDetails):
        if details.category == RideCategory.SHOP and details.sells:
            return ", ".join(item_name(item) for item in details.sells)
        return next(iter(ride_type_names(details)), None)
    if isinstance(details, FootpathDetails) and details.is_queue:
        return messages.DESCRIPTION_QUEUE
    return None


def detail_facts(object_type: ObjectType, details: ObjectDetails | None) -> list[str]:
    type_name = messages.OBJECT_TYPE_NAMES[object_type]
    if isinstance(details, RideDetails):
        return ride_facts(details)
    if isinstance(details, FootpathDetails):
        return [type_name, *footpath_facts(details)]
    return [type_name]


def trait_facts(traits: ObjectTraits) -> list[str]:
    facts: list[str] = []
    if traits.tile_count is not None and traits.tile_count > 1:
        facts.append(messages.DESCRIPTION_TILES.format(count=traits.tile_count))
    if traits.height is not None:
        facts.append(messages.DESCRIPTION_HEIGHT.format(height=traits.height))
    colours = sum((traits.has_primary_colour, traits.has_secondary_colour, traits.has_tertiary_colour))
    if colours:
        facts.append(messages.DESCRIPTION_RECOLORABLE.format(count=colours))
    return facts


def describe(object_type: ObjectType, record: ObjectRecord) -> str:
    """Sums an object up in one line: what it is, then the facts that help to choose it."""
    return SEPARATOR.join(detail_facts(object_type, record.details) + trait_facts(record.traits))
