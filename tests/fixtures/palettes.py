import pytest

from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.catalog.details.model import WaterDetails
from objectselector.custom_palettes.recipe import PaletteRecipe, blank_recipe
from objectselector.graphics.colors import Color
from objectselector.graphics.water_palettes import GENERAL_START, SET_SIZE, WaterPalettes, place_general
from objectselector.objects.types import ObjectType
from tests.fixtures.views import entry


def water_set(red: int) -> tuple[Color, ...]:
    return tuple((red, 60 + position * 8, 140) for position in range(SET_SIZE))


@pytest.fixture
def start_palettes() -> WaterPalettes:
    """The standard RCT2 colors with distinct, slightly darker water sets for each weather level."""
    return WaterPalettes(
        general=place_general(GENERAL_START, []),
        waves=(water_set(40), water_set(30), water_set(20)),
        sparkles=(water_set(200), water_set(160), water_set(120)),
        allow_ducks=True,
    )


@pytest.fixture
def blank(start_palettes: WaterPalettes) -> PaletteRecipe:
    return blank_recipe(start_palettes)


BLUE_WATER = "json:a.water.blue"
GREEN_WATER = "json:a.water.green"
SHARED_PALETTE_TOKEN = "abcdef0123456789abcdef0123456789"
SHARED_PALETTE = f"json:objectselector.water.{SHARED_PALETTE_TOKEN}"


def water_entry(identifier: str, name: str, palettes: WaterPalettes) -> ObjectEntry:
    item = entry(f"{identifier}.parkobj", identifier, ObjectType.WATER, set_key=identifier, themes=[])
    details = WaterDetails(kind="water", palettes=palettes)
    item.record = item.record.model_copy(update={"details": details, "name": name})
    return item


@pytest.fixture
def water_view(view: CatalogView, start_palettes: WaterPalettes) -> CatalogView:
    """``view`` with two water objects, "Blue water" and "Green water", and "Shared lake", a water object the
    selector exported elsewhere whose palette isn't stored here."""
    green = start_palettes.model_copy(update={"general": place_general(GENERAL_START, [(0, 200, 0)])})
    items = (
        water_entry("a.water.blue", "Blue water", start_palettes),
        water_entry("a.water.green", "Green water", green),
        water_entry(f"objectselector.water.{SHARED_PALETTE_TOKEN}", "Shared lake", start_palettes),
    )
    for item in items:
        view.objects[item.key] = item
        view.sets[item.key] = [item.key]
        view.records[item.path] = item.record
    view.exported.palettes[SHARED_PALETTE] = view.objects[SHARED_PALETTE]
    return view
