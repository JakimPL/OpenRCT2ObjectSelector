import pytest

from objectselector.custom_palettes.recipe import PaletteRecipe, blank_recipe
from objectselector.graphics.colors import Color
from objectselector.graphics.water_palettes import GENERAL_START, SET_SIZE, WaterPalettes, place_general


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
