from dataclasses import dataclass

import pytest
from pydantic import ValidationError

from objectselector.custom_palettes.recipe import NEUTRAL, UNTOUCHED, Adjustment, Layer, PaletteRecipe, WaterSet
from objectselector.graphics.water_palettes import WaterPalettes


@dataclass(frozen=True)
class BadRecipeCase:
    ramps: dict[int, Layer]
    other: dict[int, tuple[int, int, int]]
    waves: Layer


PINNED_FAR = Layer(adjustment=NEUTRAL, pins={20: (0, 0, 0)})


def recipe_with(case: BadRecipeCase) -> PaletteRecipe:
    return PaletteRecipe(
        whole=NEUTRAL,
        ramps=case.ramps,
        other=case.other,
        waves=case.waves,
        sparkles=UNTOUCHED,
        automatic_weather=False,
        allow_ducks=False,
    )


@pytest.mark.parametrize(
    "case",
    [
        BadRecipeCase(ramps={18: UNTOUCHED}, other={}, waves=UNTOUCHED),
        BadRecipeCase(ramps={2: PINNED_FAR}, other={}, waves=UNTOUCHED),
        BadRecipeCase(ramps={}, other={230: (0, 0, 0)}, waves=UNTOUCHED),
        BadRecipeCase(ramps={}, other={226: (0, 300, 0)}, waves=UNTOUCHED),
        BadRecipeCase(ramps={}, other={}, waves=PINNED_FAR),
    ],
)
def test_recipes_keep_edits_inside_the_palette(case: BadRecipeCase) -> None:
    with pytest.raises(ValidationError):
        recipe_with(case)


def test_sliders_stay_within_their_range() -> None:
    with pytest.raises(ValidationError):
        Adjustment(hue=181, saturation=0, lightness=0, contrast=0, warmth=0)
    with pytest.raises(ValidationError):
        Adjustment(hue=0, saturation=0, lightness=0, contrast=-101, warmth=0)


def test_pinned_colors_stay_within_channel_range() -> None:
    with pytest.raises(ValidationError):
        Layer(adjustment=NEUTRAL, pins={0: (256, 0, 0)})


def test_blank_recipe_starts_untouched(blank: PaletteRecipe, start_palettes: WaterPalettes) -> None:
    assert blank.whole.is_neutral
    assert blank.water_layer(WaterSet.WAVES).is_untouched
    assert blank.water_layer(WaterSet.SPARKLES).is_untouched
    assert blank.allow_ducks == start_palettes.allow_ducks


def test_recipes_read_back_from_json(blank: PaletteRecipe) -> None:
    recipe = blank.model_copy(update={"ramps": {3: Layer(adjustment=NEUTRAL, pins={11: (1, 2, 3)})}})
    assert PaletteRecipe.model_validate_json(recipe.model_dump_json()) == recipe
