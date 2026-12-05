from dataclasses import dataclass

import numpy as np
import pytest

from objectselector.custom_palettes.mixing import (
    RampOrSet,
    adjust,
    base_color_adjustment,
    resolve,
    to_array,
    to_hsl,
    weather_versions,
)
from objectselector.custom_palettes.ramps import MIDDLE_SET_COLOR, MIDDLE_SHADE, general_position, ramp_positions
from objectselector.custom_palettes.recipe import NEUTRAL, Adjustment, Layer, PaletteRecipe, WaterSet
from objectselector.graphics.colors import Color
from objectselector.graphics.water_palettes import WaterPalettes

WARM = Adjustment(hue=0, saturation=0, lightness=0, contrast=0, warmth=40)
REDDER = Adjustment(hue=-60, saturation=30, lightness=0, contrast=0, warmth=0)
BASE_TOLERANCE = 6


def sliders(*, hue: int, saturation: int, lightness: int, contrast: int) -> Adjustment:
    return Adjustment(hue=hue, saturation=saturation, lightness=lightness, contrast=contrast, warmth=0)


def test_a_blank_recipe_gives_back_the_start_palette(start_palettes: WaterPalettes, blank: PaletteRecipe) -> None:
    assert resolve(start_palettes, blank) == start_palettes


def test_whole_palette_changes_every_editable_color(start_palettes: WaterPalettes, blank: PaletteRecipe) -> None:
    result = resolve(start_palettes, blank.model_copy(update={"whole": WARM}))
    assert result.general[general_position(100)] != start_palettes.general[general_position(100)]
    assert result.general[general_position(232)] == start_palettes.general[general_position(232)]
    assert result.waves[0] != start_palettes.waves[0]


def test_a_ramp_layer_changes_only_its_ramp(start_palettes: WaterPalettes, blank: PaletteRecipe) -> None:
    recipe = blank.model_copy(update={"ramps": {5: Layer(adjustment=REDDER, pins={})}})
    result = resolve(start_palettes, recipe)
    changed = [position for position, color in enumerate(result.general) if color != start_palettes.general[position]]
    assert set(changed) <= set(ramp_positions(5))
    assert changed


def test_a_set_shade_beats_every_slider(start_palettes: WaterPalettes, blank: PaletteRecipe) -> None:
    recipe = blank.model_copy(
        update={"whole": WARM, "ramps": {5: Layer(adjustment=REDDER, pins={11: (1, 2, 3)})}, "other": {240: (4, 5, 6)}}
    )
    result = resolve(start_palettes, recipe)
    assert result.general[ramp_positions(5)[11]] == (1, 2, 3)
    assert result.general[general_position(240)] == (4, 5, 6)


def test_water_layers_and_ducks_follow_the_recipe(start_palettes: WaterPalettes, blank: PaletteRecipe) -> None:
    recipe = blank.model_copy(update={"sparkles": Layer(adjustment=NEUTRAL, pins={0: (9, 9, 9)}), "allow_ducks": False})
    result = resolve(start_palettes, recipe)
    assert result.sparkles[0][0] == (9, 9, 9)
    assert result.sparkles[1] == start_palettes.sparkles[1]
    assert result.waves == start_palettes.waves
    assert not result.allow_ducks


def test_automatic_weather_darkens_the_normal_colors(start_palettes: WaterPalettes, blank: PaletteRecipe) -> None:
    result = resolve(start_palettes, blank.model_copy(update={"automatic_weather": True}))
    lightness = [to_hsl(to_array(colors))[:, 2].mean() for colors in result.waves]
    assert lightness[0] > lightness[1] > lightness[2]
    assert result.waves[0] == start_palettes.waves[0]


def test_weather_versions_keep_the_hue() -> None:
    colors = to_array([(200, 80, 40), (40, 160, 200)])
    for darker in weather_versions(colors):
        np.testing.assert_allclose(to_hsl(darker)[:, 0], to_hsl(colors)[:, 0], atol=0.02)


def test_extreme_sliders_clamp_at_white_and_black() -> None:
    colors = to_array([(0, 0, 0), (255, 255, 255), (120, 40, 200)])
    lighter = adjust(colors, sliders(hue=0, saturation=0, lightness=100, contrast=100))
    darker = adjust(colors, sliders(hue=0, saturation=0, lightness=-100, contrast=100))
    assert lighter[1].tolist() == [255, 255, 255]
    assert darker[0].tolist() == [0, 0, 0]
    warmest = adjust(colors, Adjustment(hue=0, saturation=0, lightness=0, contrast=0, warmth=100))
    assert warmest[1].tolist()[0] == 255
    assert warmest[0].tolist()[2] == 0


def test_raising_saturation_colors_greys() -> None:
    grey = to_array([(128, 128, 128)])
    assert to_hsl(adjust(grey, sliders(hue=0, saturation=60, lightness=0, contrast=0)))[0, 1] > 0.5


@dataclass(frozen=True)
class BaseColorCase:
    target: RampOrSet
    color: Color
    contrast: int


@pytest.mark.parametrize(
    "case",
    [
        BaseColorCase(target=5, color=(214, 120, 40), contrast=0),
        BaseColorCase(target=0, color=(60, 90, 200), contrast=0),
        BaseColorCase(target=13, color=(30, 140, 60), contrast=30),
        BaseColorCase(target=WaterSet.WAVES, color=(150, 40, 120), contrast=-20),
        BaseColorCase(target=WaterSet.SPARKLES, color=(250, 230, 120), contrast=0),
    ],
)
def test_base_color_moves_the_middle_shade_to_the_picked_color(
    start_palettes: WaterPalettes, blank: PaletteRecipe, case: BaseColorCase
) -> None:
    contrasted = sliders(hue=0, saturation=0, lightness=0, contrast=case.contrast)
    if isinstance(case.target, WaterSet):
        recipe = blank.model_copy(update={case.target.value: Layer(adjustment=contrasted, pins={})})
    else:
        recipe = blank.model_copy(update={"ramps": {case.target: Layer(adjustment=contrasted, pins={})}})
    recipe = recipe.model_copy(update={"whole": WARM})
    adjustment = base_color_adjustment(start_palettes, recipe, case.target, case.color)
    assert adjustment.contrast == case.contrast
    layer = Layer(adjustment=adjustment, pins={})
    if isinstance(case.target, WaterSet):
        result = resolve(start_palettes, recipe.model_copy(update={case.target.value: layer}))
        sets = result.waves if case.target == WaterSet.WAVES else result.sparkles
        middle = sets[0][MIDDLE_SET_COLOR]
    else:
        result = resolve(start_palettes, recipe.model_copy(update={"ramps": {case.target: layer}}))
        middle = result.general[ramp_positions(case.target)[MIDDLE_SHADE]]
    assert np.abs(np.array(middle) - np.array(case.color)).max() <= BASE_TOLERANCE
