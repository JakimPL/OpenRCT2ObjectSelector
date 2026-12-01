from collections.abc import Callable
from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector.browse.listings import Listing, listing_of
from objectselector.browse.states import SelectionState
from objectselector.browse.view import CatalogView, ObjectEntry, Theme, ThemeSource
from objectselector.catalog.details.model import RideDetails
from objectselector.decisions.model import Decision, State
from objectselector.objects.rides import RideCategory, ride_type_by_identifier
from objectselector.objects.types import ObjectType
from objectselector.quality.report import IssueCode


class StatusFilter(StrEnum):
    ALL = "all"
    UNDECIDED = "undecided"
    KEPT = "kept"
    REJECTED = "rejected"
    PARTLY = "partly"


class ThemeFilter(StrEnum):
    ALL = "all"
    WITH_THEME = "with_theme"
    WITHOUT_THEME = "without_theme"


class SourceFilter(StrEnum):
    ALL = "all"
    BUILT_IN = "built_in"
    CUSTOM = "custom"
    YOURS = "yours"


SOURCE_FILTERS: Final[dict[SourceFilter, ThemeSource]] = {
    SourceFilter.BUILT_IN: ThemeSource.BUILT_IN,
    SourceFilter.CUSTOM: ThemeSource.CUSTOM,
    SourceFilter.YOURS: ThemeSource.YOURS,
}


class ObjectSort(StrEnum):
    NAME = "name"
    THEME = "theme"
    AUTHOR = "author"
    COLORS = "colors"
    QUALITY = "quality"
    RIDE_TYPE = "ride_type"


class ThemeSort(StrEnum):
    NAME = "name"
    SIZE = "size"


class RideFilter(BaseModel):
    """Narrows rides to a category, one ride type or stalls selling one item, and can group cards by ride type."""

    model_config = ConfigDict(frozen=True)

    category: RideCategory | None
    ride_type: str | None
    sells: str | None
    group_by_ride_type: bool


class ObjectQuery(BaseModel):
    """Filters and order for the Objects view; ``by_set`` shows one card per color set."""

    model_config = ConfigDict(frozen=True)

    listing: Listing
    text: str
    by_set: bool
    status: StatusFilter
    theme: ThemeFilter
    problem: IssueCode | None
    sort: ObjectSort
    rides: RideFilter


NO_RIDE_FILTER: Final = RideFilter(category=None, ride_type=None, sells=None, group_by_ride_type=False)
LAST_SORT_TEXT: Final = "￿"


class ThemeQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    text: str
    source: SourceFilter
    status: StatusFilter
    contains: ObjectType | None
    sort: ThemeSort


STATE_FILTERS: Final[dict[StatusFilter, State]] = {
    StatusFilter.UNDECIDED: State.UNDECIDED,
    StatusFilter.KEPT: State.KEEP,
    StatusFilter.REJECTED: State.REJECT,
}


def card_members(view: CatalogView, key: str, *, by_set: bool) -> list[str]:
    return view.sets[key] if by_set else [key]


def object_matches(entry: ObjectEntry, query: ObjectQuery, members: list[ObjectEntry]) -> bool:
    if query.text and not any(query.text.lower() in member.search_text for member in members):
        return False
    if query.theme == ThemeFilter.WITH_THEME and not any(member.themes for member in members):
        return False
    if query.theme == ThemeFilter.WITHOUT_THEME and any(member.themes for member in members):
        return False
    if query.problem is not None and not any(query.problem in member.quality.issues for member in members):
        return False
    return listing_of(entry.object_type, entry.record) == query.listing and ride_matches(entry, query.rides)


def ride_matches(entry: ObjectEntry, rides: RideFilter) -> bool:
    details = entry.record.details
    if not isinstance(details, RideDetails):
        return rides.category is None and rides.ride_type is None and rides.sells is None
    if rides.category is not None and details.category != rides.category:
        return False
    if rides.ride_type is not None and rides.ride_type not in details.ride_types:
        return False
    return rides.sells is None or rides.sells in details.sells


def ride_type_name(entry: ObjectEntry) -> str | None:
    """The name of the first ride type of a ride, which is the one the game files it under."""
    details = entry.record.details
    if not isinstance(details, RideDetails) or not details.ride_types:
        return None
    ride_type = ride_type_by_identifier(details.ride_types[0])
    return ride_type.name if ride_type is not None else None


def status_matches(view: CatalogView, state: SelectionState, key: str, query: ObjectQuery) -> bool:
    summary = state.summarize_set(card_members(view, key, by_set=query.by_set))
    if query.status == StatusFilter.ALL:
        return True
    if query.status == StatusFilter.PARTLY:
        return summary.mixed
    return summary.state == STATE_FILTERS[query.status]


def object_sort_key(view: CatalogView, query: ObjectQuery) -> Callable[[ObjectEntry], tuple[str | int, ...]]:
    def themes_of(entry: ObjectEntry) -> str:
        return min((view.themes[theme].name.lower() for theme in entry.themes), default="￿")

    def ordered(entry: ObjectEntry) -> tuple[str | int, ...]:
        name = entry.name.lower()
        match query.sort:
            case ObjectSort.RIDE_TYPE:
                return (ride_type_name(entry) or LAST_SORT_TEXT, name)
            case ObjectSort.THEME:
                return (themes_of(entry), name)
            case ObjectSort.AUTHOR:
                return ((entry.record.authors or ("￿",))[0].lower(), name)
            case ObjectSort.COLORS:
                return (-len(view.sets[entry.set_key]), name)
            case ObjectSort.QUALITY:
                return (entry.quality.score, name)
            case _:
                return (name,)

    def key(entry: ObjectEntry) -> tuple[str | int, ...]:
        if query.rides.group_by_ride_type:
            return (ride_type_name(entry) or LAST_SORT_TEXT, *ordered(entry))
        return ordered(entry)

    return key


def find_objects(view: CatalogView, state: SelectionState, query: ObjectQuery) -> list[str]:
    """Returns card keys in display order: set keys when grouping by set, object keys otherwise."""
    candidates = view.sets if query.by_set else {key: [key] for key in view.objects}
    found: list[ObjectEntry] = []
    for key, member_keys in candidates.items():
        entry = view.objects[key]
        members = [view.objects[member] for member in member_keys]
        if object_matches(entry, query, members) and status_matches(view, state, key, query):
            found.append(entry)
    found.sort(key=object_sort_key(view, query))
    return [entry.key for entry in found]


def theme_status_matches(state: SelectionState, theme: Theme, status: StatusFilter) -> bool:
    summary = state.summarize_theme(theme.key, theme.members)
    match status:
        case StatusFilter.ALL:
            return True
        case StatusFilter.UNDECIDED:
            return summary.decision is None
        case StatusFilter.KEPT:
            return summary.decision == Decision.KEEP
        case StatusFilter.REJECTED:
            return summary.decision == Decision.REJECT
        case StatusFilter.PARTLY:
            return summary.partly_kept


def theme_matches(view: CatalogView, state: SelectionState, theme: Theme, query: ThemeQuery) -> bool:
    if query.source != SourceFilter.ALL and theme.source != SOURCE_FILTERS[query.source]:
        return False
    if query.text and query.text.lower() not in theme.search_text:
        return False
    if query.contains is not None and not any(
        view.objects[member].object_type == query.contains for member in theme.members
    ):
        return False
    return theme_status_matches(state, theme, query.status)


def find_themes(view: CatalogView, state: SelectionState, query: ThemeQuery) -> list[str]:
    found = [theme for theme in view.themes.values() if theme_matches(view, state, theme, query)]
    if query.sort == ThemeSort.SIZE:
        found.sort(key=lambda theme: (-len(theme.members), theme.name.lower()))
    else:
        found.sort(key=lambda theme: theme.name.lower())
    return [theme.key for theme in found]
