from objectselector.browse.listings import Listing
from objectselector.browse.queries import (
    NO_RIDE_FILTER,
    ObjectQuery,
    ObjectSort,
    SourceFilter,
    StatusFilter,
    ThemeFilter,
    ThemeQuery,
    ThemeSort,
    find_objects,
    find_themes,
)
from objectselector.browse.states import compute_state
from objectselector.browse.view import CatalogView
from objectselector.custom_themes.keys import custom_key
from objectselector.decisions.model import Decision
from objectselector.objects.types import ObjectType
from objectselector.quality.report import IssueCode
from tests.fixtures.views import VILLAGE_TOKEN

CASTLE = "json:a.scenery_group.castle"
GARDEN = "json:a.scenery_group.garden"
RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"

WALLS = ObjectQuery(
    listing=Listing.WALL,
    text="",
    by_set=True,
    status=StatusFilter.ALL,
    theme=ThemeFilter.ALL,
    problem=None,
    sort=ObjectSort.NAME,
    rides=NO_RIDE_FILTER,
)
THEMES = ThemeQuery(text="", source=SourceFilter.ALL, status=StatusFilter.ALL, contains=None, sort=ThemeSort.NAME)


def test_sets_collapse_colors_and_split_on_request(view: CatalogView) -> None:
    state = compute_state(view, {}, {})
    assert find_objects(view, state, WALLS) == [RED]
    assert find_objects(view, state, WALLS.model_copy(update={"by_set": False})) == [BLUE, RED]


def test_object_filters(view: CatalogView) -> None:
    state = compute_state(view, {BLUE: Decision.KEEP}, {})
    assert find_objects(view, state, WALLS.model_copy(update={"status": StatusFilter.KEPT})) == [RED]
    assert find_objects(view, state, WALLS.model_copy(update={"status": StatusFilter.PARTLY})) == [RED]
    assert find_objects(view, state, WALLS.model_copy(update={"status": StatusFilter.REJECTED})) == []
    assert find_objects(view, state, WALLS.model_copy(update={"text": "BLUE"})) == [RED]
    assert find_objects(view, state, WALLS.model_copy(update={"theme": ThemeFilter.WITHOUT_THEME})) == []
    small = WALLS.model_copy(update={"listing": Listing.SMALL_SCENERY, "problem": IssueCode.TINY})
    assert find_objects(view, state, small) == [TOWER]
    assert find_objects(view, state, small.model_copy(update={"theme": ThemeFilter.WITH_THEME})) == [TOWER]


def test_object_sorts_run(view: CatalogView) -> None:
    state = compute_state(view, {}, {})
    for sort in ObjectSort:
        query = WALLS.model_copy(update={"by_set": False, "sort": sort})
        assert sorted(find_objects(view, state, query)) == [BLUE, RED]
    colors = WALLS.model_copy(update={"by_set": False, "sort": ObjectSort.COLORS})
    assert find_objects(view, state, colors) == [BLUE, RED]


def test_theme_filters_and_sorts(view: CatalogView) -> None:
    state = compute_state(view, {TOWER: Decision.KEEP}, {CASTLE: Decision.REJECT})
    assert find_themes(view, state, THEMES) == [CASTLE, GARDEN]
    assert find_themes(view, state, THEMES.model_copy(update={"sort": ThemeSort.SIZE})) == [CASTLE, GARDEN]
    assert find_themes(view, state, THEMES.model_copy(update={"status": StatusFilter.REJECTED})) == [CASTLE]
    assert find_themes(view, state, THEMES.model_copy(update={"status": StatusFilter.UNDECIDED})) == [GARDEN]
    assert find_themes(view, state, THEMES.model_copy(update={"status": StatusFilter.PARTLY})) == [CASTLE, GARDEN]
    assert find_themes(view, state, THEMES.model_copy(update={"status": StatusFilter.KEPT})) == []
    assert find_themes(view, state, THEMES.model_copy(update={"contains": ObjectType.WALL})) == [CASTLE]
    assert find_themes(view, state, THEMES.model_copy(update={"text": "garden"})) == [GARDEN]
    assert find_themes(view, state, THEMES.model_copy(update={"source": SourceFilter.BUILT_IN})) == []
    assert find_themes(view, state, THEMES.model_copy(update={"source": SourceFilter.CUSTOM})) == [CASTLE, GARDEN]


def test_themes_of_yours_are_found_by_source_and_name(village_view: CatalogView) -> None:
    village = custom_key(VILLAGE_TOKEN)
    state = compute_state(village_view, {}, {})
    assert find_themes(village_view, state, THEMES) == [CASTLE, GARDEN, village]
    assert find_themes(village_view, state, THEMES.model_copy(update={"source": SourceFilter.YOURS})) == [village]
    assert find_themes(village_view, state, THEMES.model_copy(update={"source": SourceFilter.CUSTOM})) == [
        CASTLE,
        GARDEN,
    ]
    assert find_themes(village_view, state, THEMES.model_copy(update={"text": "VILL"})) == [village]
