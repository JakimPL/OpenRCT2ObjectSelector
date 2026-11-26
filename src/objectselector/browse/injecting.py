from typing import Final

from objectselector.browse.states import SelectionState
from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.catalog.details.model import RideDetails
from objectselector.catalog.record import SourceKind
from objectselector.decisions.model import Decision, State
from objectselector.export.injection import Addition, ResearchFacts, Wanted, Wish, split_by_openrct2
from objectselector.export.park_state import Identified, Identify, file_name
from objectselector.formats.park.research import ResearchCategory, ResearchKind
from objectselector.objects.reference import ObjectReference
from objectselector.objects.rides import RideCategory, ride_type_number
from objectselector.objects.types import ObjectType
from objectselector.similarity.grouping import preference

STATE_WISHES: Final[dict[State, Wish]] = {
    State.KEEP: Wish.KEEP,
    State.REJECT: Wish.REJECT,
    State.UNDECIDED: Wish.UNDECIDED,
}
THEME_WISHES: Final[dict[Decision, Wish]] = {Decision.KEEP: Wish.KEEP, Decision.REJECT: Wish.REJECT}
RESEARCH_CATEGORIES: Final[dict[RideCategory, ResearchCategory]] = {
    RideCategory.TRANSPORT: ResearchCategory.TRANSPORT,
    RideCategory.GENTLE: ResearchCategory.GENTLE,
    RideCategory.ROLLER_COASTER: ResearchCategory.ROLLER_COASTER,
    RideCategory.THRILL: ResearchCategory.THRILL,
    RideCategory.WATER: ResearchCategory.WATER,
    RideCategory.SHOP: ResearchCategory.SHOP,
}
UNKNOWN_PREFIX: Final = "unknown:"
PATH_PART_TYPES: Final = frozenset({ObjectType.FOOTPATH_SURFACE, ObjectType.FOOTPATH_RAILINGS})


def research_facts(entry: ObjectEntry) -> ResearchFacts | None:
    """What a research entry needs for a ride or theme; rides of an unknown type get none."""
    if entry.object_type == ObjectType.SCENERY_GROUP:
        return ResearchFacts(kind=ResearchKind.SCENERY_GROUP, base_ride_type=0, category=ResearchCategory.SCENERY_GROUP)
    details = entry.record.details
    if not isinstance(details, RideDetails) or not details.ride_types or details.category is None:
        return None
    number = ride_type_number(details.ride_types[0])
    if number is None:
        return None
    return ResearchFacts(kind=ResearchKind.RIDE, base_ride_type=number, category=RESEARCH_CATEGORIES[details.category])


def wishes(view: CatalogView, state: SelectionState) -> dict[str, Wish]:
    """One wish per catalog object: its resolved state, or for a scenery group the decision on its theme."""
    result: dict[str, Wish] = {}
    for key, entry in view.objects.items():
        if entry.object_type == ObjectType.SCENERY_GROUP:
            decision = state.themes.get(key)
            result[key] = THEME_WISHES[decision] if decision is not None else Wish.UNDECIDED
        else:
            result[key] = STATE_WISHES[state.objects[key].state]
    return result


def path_parts(view: CatalogView, key: str) -> list[str]:
    """The surface, queue and railings shipped with OpenRCT2 that look like an original footpath's pieces."""
    parts: list[str] = []
    for owners in view.same_look(key).values():
        shipped = [
            view.objects[owner]
            for owner in owners
            if view.objects[owner].object_type in PATH_PART_TYPES
            and view.objects[owner].record.source == SourceKind.BUILT_IN
        ]
        if shipped:
            parts.append(min(shipped, key=lambda entry: preference(entry.record)).key)
    return parts


def kept_keys(view: CatalogView, all_wishes: dict[str, Wish]) -> list[str]:
    """The kept objects, each original footpath followed by the OpenRCT2 pieces that take its place in a park.

    A piece the selection rejects stays out.
    """
    keys: dict[str, None] = {}
    for key, wish in all_wishes.items():
        if wish != Wish.KEEP:
            continue
        keys[key] = None
        if split_by_openrct2(view.objects[key].reference):
            keys.update((part, None) for part in path_parts(view, key) if all_wishes[part] != Wish.REJECT)
    return list(keys)


def addition(entry: ObjectEntry) -> Addition:
    return Addition(
        object_type=entry.object_type,
        identity=entry.key,
        name=entry.name,
        reference=entry.reference,
        research=research_facts(entry),
    )


def wanted(view: CatalogView, state: SelectionState) -> Wanted:
    """Describes a selection to the injection rules, with the file each kept object would be loaded from."""
    all_wishes = wishes(view, state)
    additions = tuple(addition(view.objects[key]) for key in kept_keys(view, all_wishes))
    return Wanted(wishes=all_wishes, additions=additions)


def catalog_identity(view: CatalogView) -> Identify:
    """Knows a park's objects by their catalog identity, so a DAT file and its JSON conversion are one object."""

    def identify(object_type: ObjectType, reference: ObjectReference) -> Identified:
        key = view.resolve(reference, object_type)
        if key is None:
            return Identified(identity=f"{UNKNOWN_PREFIX}{reference.key}", name=file_name(reference))
        return Identified(identity=key, name=view.objects[key].name)

    return identify
