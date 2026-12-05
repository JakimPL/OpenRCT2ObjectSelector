from typing import Final

from objectselector.browse.states import SelectionState
from objectselector.browse.view import CatalogView, CustomThemeEntry, ObjectEntry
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
SCENERY_GROUP_RESEARCH: Final = ResearchFacts(
    kind=ResearchKind.SCENERY_GROUP, base_ride_type=0, category=ResearchCategory.SCENERY_GROUP
)


def research_facts(entry: ObjectEntry) -> ResearchFacts | None:
    """What a research entry needs for a ride or theme; rides of an unknown type get none."""
    if entry.object_type == ObjectType.SCENERY_GROUP:
        return SCENERY_GROUP_RESEARCH
    details = entry.record.details
    if not isinstance(details, RideDetails) or not details.ride_types or details.category is None:
        return None
    number = ride_type_number(details.ride_types[0])
    if number is None:
        return None
    return ResearchFacts(kind=ResearchKind.RIDE, base_ride_type=number, category=RESEARCH_CATEGORIES[details.category])


def theme_wish(state: SelectionState, key: str) -> Wish:
    decision = state.themes.get(key)
    return THEME_WISHES[decision] if decision is not None else Wish.UNDECIDED


def kept_custom_themes(view: CatalogView, state: SelectionState) -> list[CustomThemeEntry]:
    """The themes of yours the selection keeps that have objects to show, each exported as a scenery group."""
    return [theme for theme in view.custom_themes if theme.members and theme_wish(state, theme.key) == Wish.KEEP]


def kept_palettes(view: CatalogView, state: SelectionState) -> list[ObjectEntry]:
    """The palettes of yours the selection keeps, each exported as a water object."""
    return [
        entry for entry in view.objects.values() if entry.made_here and state.objects[entry.key].state == State.KEEP
    ]


def wishes(view: CatalogView, state: SelectionState) -> dict[str, Wish]:
    """One wish per catalog object and per theme of yours.

    An object follows its resolved state; a scenery group, and the group exported for a theme of yours, follows the
    decision on its theme.
    """
    result: dict[str, Wish] = {}
    for key, entry in view.objects.items():
        if entry.object_type == ObjectType.SCENERY_GROUP:
            result[key] = theme_wish(state, key)
        else:
            result[key] = STATE_WISHES[state.objects[key].state]
    for theme in view.custom_themes:
        result[theme.key] = theme_wish(state, theme.key)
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
    for key in view.objects:
        if all_wishes[key] != Wish.KEEP:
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


def theme_addition(theme: CustomThemeEntry) -> Addition:
    return Addition(
        object_type=ObjectType.SCENERY_GROUP,
        identity=theme.key,
        name=theme.name,
        reference=theme.reference,
        research=SCENERY_GROUP_RESEARCH,
    )


def wanted(view: CatalogView, state: SelectionState) -> Wanted:
    """Describes a selection to the injection rules, with the file each kept object would be loaded from.

    A kept theme of yours adds the scenery group exported for it, so the park shows it as a tab.
    """
    all_wishes = wishes(view, state)
    additions = tuple(addition(view.objects[key]) for key in kept_keys(view, all_wishes))
    themes = tuple(theme_addition(theme) for theme in kept_custom_themes(view, state))
    return Wanted(wishes=all_wishes, additions=additions + themes)


def catalog_identity(view: CatalogView) -> Identify:
    """Knows a park's objects by their catalog identity, so a DAT file and its JSON conversion are one object.

    The scenery group exported for a theme of yours is known as that theme.
    """

    def identify(object_type: ObjectType, reference: ObjectReference) -> Identified:
        key = view.resolve(reference, object_type)
        if key is None:
            return Identified(identity=f"{UNKNOWN_PREFIX}{reference.key}", name=file_name(reference))
        entry = view.objects.get(key)
        return Identified(identity=key, name=entry.name if entry is not None else view.themes[key].name)

    return identify
