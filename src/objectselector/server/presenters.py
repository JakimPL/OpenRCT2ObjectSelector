import base64
from collections import Counter
from pathlib import Path
from typing import Final

from objectselector.browse.listings import LISTING_RULES, is_themeable, listing_of
from objectselector.browse.palettes import is_adoptable, palette_source, palettes_of
from objectselector.browse.queries import ride_type_name
from objectselector.browse.rides import count_rides
from objectselector.browse.selection import kept_counts, kept_in_other_themes
from objectselector.browse.states import SelectionState
from objectselector.browse.view import CatalogView, CustomThemeEntry, ObjectEntry, Theme, ThemeEntry, file_id
from objectselector.custom_palettes.model import CustomPalette
from objectselector.custom_palettes.samples import SampleGroup, sample_pixels
from objectselector.decisions.model import State
from objectselector.errors import UnknownObjectError
from objectselector.export.limits import OBJECT_LIMITS
from objectselector.graphics.sprite import Sprite
from objectselector.objects.rides import RideCategory
from objectselector.objects.types import ObjectType
from objectselector.quality.report import ISSUES, IssueCode
from objectselector.server.descriptions import caption, describe, item_name
from objectselector.server.schemas import (
    CategoryCount,
    CustomThemeItem,
    FileItem,
    Issue,
    ListingCount,
    ObjectCard,
    ObjectDetail,
    PaletteCard,
    PaletteItem,
    PartMatch,
    ProblemCount,
    RideFacets,
    RideTypeCount,
    SampleSprite,
    ShopItemCount,
    Summary,
    ThemeCard,
    ThemeDetail,
    ThemeLink,
    ThemeMember,
    TypeCount,
    ViewItem,
    YourPalette,
)

THEME_PREVIEW_SIZE: Final = 6
SAME_LOOK_SIZE: Final = 12
OBJECT_FOLDER_MARKER: Final = "object"
BROWSABLE_TYPES: Final[tuple[ObjectType, ...]] = (
    ObjectType.SMALL_SCENERY,
    ObjectType.LARGE_SCENERY,
    ObjectType.WALL,
    ObjectType.RIDE,
    ObjectType.FOOTPATH,
    ObjectType.PATH_ADDITION,
    ObjectType.BANNER,
    ObjectType.PARK_ENTRANCE,
    ObjectType.WATER,
    ObjectType.TERRAIN_SURFACE,
    ObjectType.TERRAIN_EDGE,
    ObjectType.STATION,
    ObjectType.FOOTPATH_SURFACE,
    ObjectType.FOOTPATH_RAILINGS,
    ObjectType.MUSIC,
    ObjectType.SCENERY_GROUP,
)


def thumbnail_url(path: str) -> str:
    return f"/api/files/{file_id(path)}/thumbnail"


def view_url(path: str, index: int) -> str:
    return f"/api/files/{file_id(path)}/views/{index}"


def object_card(view: CatalogView, state: SelectionState, key: str, *, by_set: bool) -> ObjectCard:
    entry = view.objects[key]
    members = view.sets[key] if by_set else [key]
    summary = state.summarize_set(members)
    resolution = state.objects[key]
    member_entries = [view.objects[member] for member in members]
    return ObjectCard(
        key=key,
        name=entry.name,
        object_type=entry.object_type,
        thumbnail=thumbnail_url(entry.path) if entry.record.image_count else None,
        colors=len(view.sets[entry.set_key]),
        files=sum(len(member.files) for member in member_entries),
        issues=sorted({issue for member in member_entries for issue in member.quality.issues}),
        own=state.own.get(key),
        state=summary.state if by_set else resolution.state,
        origin=resolution.origin,
        mixed=summary.mixed and by_set,
        themes=len(entry.themes),
        caption=caption(entry.record),
        ride_type=ride_type_name(entry),
        removable=any(view.removable(member) for member in members),
    )


def display_path(path: str) -> str:
    """Shows a path from the object folder onward, which is the part people recognize."""
    parts = Path(path).parts
    lowered = [part.lower() for part in parts]
    if OBJECT_FOLDER_MARKER in lowered:
        return str(Path(*parts[lowered.index(OBJECT_FOLDER_MARKER) + 1 :]))
    return Path(path).name


def file_items(view: CatalogView, entry: ObjectEntry) -> list[FileItem]:
    """Lists every file of an object; the first is the preferred copy that exports use."""
    return [
        FileItem(
            identifier=file_id(path),
            path=display_path(path),
            file_format=view.records[path].file_format,
            source=view.records[path].source,
            used=index == 0,
        )
        for index, path in enumerate(entry.files)
    ]


def issue_items(codes: tuple[IssueCode, ...]) -> list[Issue]:
    return [Issue(code=code, severity=ISSUES[code][0], message=ISSUES[code][1]) for code in codes]


def part_matches(view: CatalogView, state: SelectionState, entry: ObjectEntry) -> list[PartMatch]:
    """Lists objects sharing a footpath piece, objects of another type first since those are the useful swaps."""
    matches: list[PartMatch] = []
    for kind, owners in view.same_look(entry.key).items():
        ordered = sorted(owners, key=lambda owner: view.objects[owner].object_type == entry.object_type)
        cards = [object_card(view, state, owner, by_set=False) for owner in ordered[:SAME_LOOK_SIZE]]
        matches.append(PartMatch(kind=kind, total=len(owners), objects=cards))
    return matches


def object_detail(view: CatalogView, state: SelectionState, key: str) -> ObjectDetail:
    entry = view.objects[key]
    resolution = state.objects[key]
    return ObjectDetail(
        key=key,
        name=entry.name,
        object_type=entry.object_type,
        authors=list(entry.record.authors),
        description=describe(entry.object_type, entry.record),
        themeable=is_themeable(entry.object_type, entry.record),
        views=[
            ViewItem(url=view_url(entry.path, index), role=view.role, number=view.number)
            for index, view in enumerate(entry.record.views)
        ],
        own=state.own.get(key),
        state=resolution.state,
        origin=resolution.origin,
        colors=[object_card(view, state, member, by_set=False) for member in view.sets[entry.set_key]],
        files=file_items(view, entry),
        neighbors=[
            object_card(view, state, neighbor, by_set=True)
            for neighbor in view.neighbors_of.get(entry.set_key, [])
            if neighbor in view.sets
        ],
        same_look=part_matches(view, state, entry),
        issues=issue_items(entry.quality.issues),
        themes=[
            ThemeLink(
                key=theme,
                name=view.themes[theme].name,
                source=view.themes[theme].source,
                decision=state.themes.get(theme),
            )
            for theme in entry.themes
        ],
        removable=view.removable(key),
    )


def theme_removable(view: CatalogView, theme: Theme) -> bool:
    """Whether the theme's scenery group file can be taken out of the library; themes of yours have no such file."""
    match theme:
        case ThemeEntry(key=key):
            return view.removable(key)
        case _:
            return False


def theme_card(view: CatalogView, state: SelectionState, key: str) -> ThemeCard:
    theme = view.themes[key]
    summary = state.summarize_theme(key, theme.members)
    members = [view.objects[member] for member in theme.members]
    with_pictures = [member for member in members if member.record.image_count]
    return ThemeCard(
        key=key,
        name=theme.name,
        icon=thumbnail_url(theme.icon_path) if theme.icon_path is not None else None,
        source=theme.source,
        members=len(members),
        type_counts=dict(Counter(member.object_type for member in members)),
        preview=[thumbnail_url(member.path) for member in with_pictures[:THEME_PREVIEW_SIZE]],
        decision=summary.decision,
        kept_members=summary.kept_members,
        own_choices=summary.own_choices,
        shared_members=sum(1 for member in members if len(member.themes) > 1),
        members_with_issues=sum(1 for member in members if member.quality.issues),
        removable=theme_removable(view, theme),
        adoptable=isinstance(theme, ThemeEntry) and theme.exported_theme is not None,
        custom_members=sum(1 for member in theme.members if view.removable(member)),
    )


def custom_theme_item(view: CatalogView, key: str) -> CustomThemeItem:
    """Raises:
    UnknownObjectError: the view holds no theme of yours with this key.
    """
    theme = view.theme(key)
    if not isinstance(theme, CustomThemeEntry):
        raise UnknownObjectError(key)
    return CustomThemeItem(
        key=key,
        name=theme.name,
        icon=theme.icon,
        icon_url=thumbnail_url(theme.icon_path) if theme.icon_path is not None else None,
        members=theme.members,
    )


def theme_detail(view: CatalogView, state: SelectionState, key: str) -> ThemeDetail:
    return ThemeDetail(
        theme=theme_card(view, state, key),
        members=[
            ThemeMember(
                **object_card(view, state, member, by_set=False).model_dump(),
                other_kept_themes=kept_in_other_themes(view.objects[member], state, key),
            )
            for member in view.themes[key].members
        ],
    )


def listing_counts(view: CatalogView, state: SelectionState) -> list[ListingCount]:
    """Counts objects, color sets and kept objects per listing, leaving out listings the catalog has none of."""
    listings = {key: listing_of(entry.object_type, entry.record) for key, entry in view.objects.items()}
    objects = Counter(listings.values())
    sets = Counter(listings[key] for key in view.sets)
    kept = Counter(listings[key] for key, resolution in state.objects.items() if resolution.state == State.KEEP)
    return [
        ListingCount(
            listing=rule.listing,
            group=rule.group,
            object_type=rule.object_type,
            themeable=rule.themeable,
            objects=objects[rule.listing],
            sets=sets[rule.listing],
            kept=kept[rule.listing],
        )
        for rule in LISTING_RULES
        if objects[rule.listing]
    ]


def ride_facets(view: CatalogView) -> RideFacets:
    counts = count_rides(view)
    return RideFacets(
        categories=[
            CategoryCount(category=category, objects=counts.categories[category])
            for category in RideCategory
            if category in counts.categories
        ],
        ride_types=[
            RideTypeCount(identifier=kind.identifier, name=kind.name, category=kind.category, objects=count)
            for kind, count in sorted(counts.ride_types.items(), key=lambda item: item[0].name)
        ],
        shop_items=[
            ShopItemCount(identifier=item, name=item_name(item), objects=count)
            for item, count in sorted(counts.shop_items.items())
        ],
    )


def selection_summary(view: CatalogView, state: SelectionState) -> Summary:
    objects = Counter(entry.object_type for entry in view.objects.values())
    sets = Counter(view.objects[key].object_type for key in view.sets)
    kept = kept_counts(view, state)
    problems = Counter(issue for entry in view.objects.values() for issue in entry.quality.issues)
    decided_sets = sum(1 for members in view.sets.values() if state.summarize_set(members).state != State.UNDECIDED)
    return Summary(
        types=[
            TypeCount(
                object_type=object_type,
                objects=objects[object_type],
                sets=sets[object_type],
                kept=kept[object_type],
                limit=OBJECT_LIMITS[object_type],
            )
            for object_type in BROWSABLE_TYPES
            if objects[object_type]
        ],
        listings=listing_counts(view, state),
        problems=[
            ProblemCount(code=code, message=ISSUES[code][1], count=count) for code, count in problems.most_common()
        ],
        extra_copies=sum(len(entry.files) - 1 for entry in view.objects.values()),
        damaged_files=len(view.broken),
        themes=len(view.themes),
        decided_themes=sum(1 for key in view.themes if key in state.themes),
        sets=len(view.sets),
        decided_sets=decided_sets,
    )


def your_palette(palette: CustomPalette) -> YourPalette:
    return YourPalette(start_name=palette.start_name, start=palette.start, recipe=palette.recipe)


def palette_card(view: CatalogView, state: SelectionState, key: str, stored: dict[str, CustomPalette]) -> PaletteCard:
    """Raises:
    UnknownObjectError: the view holds no water object with readable colors under ``key``.
    """
    entry = view.object(key)
    palettes = palettes_of(entry)
    if palettes is None:
        raise UnknownObjectError(key)
    resolution = state.objects[key]
    mine = stored.get(key)
    return PaletteCard(
        key=key,
        name=entry.name,
        source=palette_source(entry),
        authors=list(entry.record.authors),
        adoptable=is_adoptable(view, entry),
        own=state.own.get(key),
        state=resolution.state,
        origin=resolution.origin,
        palettes=palettes,
        yours=your_palette(mine) if mine is not None else None,
    )


def palette_item(palette: CustomPalette) -> PaletteItem:
    return PaletteItem(key=palette.key, name=palette.name, yours=your_palette(palette), palettes=palette.palettes)


def sample_sprite(entry: ObjectEntry, group: SampleGroup, picture: Sprite) -> SampleSprite:
    pixels = sample_pixels(picture)
    return SampleSprite(
        key=entry.key,
        name=entry.name,
        group=group,
        width=int(pixels.shape[1]),
        height=int(pixels.shape[0]),
        pixels=base64.b64encode(pixels.tobytes()).decode("ascii"),
    )
