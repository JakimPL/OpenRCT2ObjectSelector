from collections.abc import Sequence
from typing import Final

import numpy as np

from objectselector.custom_palettes.ramps import (
    EDITABLE_POSITIONS,
    MIDDLE_SET_COLOR,
    MIDDLE_SHADE,
    general_position,
    ramp_positions,
)
from objectselector.custom_palettes.recipe import (
    HUE_LIMIT,
    PERCENT_LIMIT,
    UNTOUCHED,
    Adjustment,
    Layer,
    PaletteRecipe,
    WaterSet,
)
from objectselector.graphics.color_space import UnitArray, hsl_to_rgb, rgb_to_hsl
from objectselector.graphics.colors import Color
from objectselector.graphics.palette import ColorArray
from objectselector.graphics.water_palettes import WaterPalettes

CHANNEL_SCALE: Final = 255.0
FULL_TURN: Final = 360
LIGHTNESS_SPAN: Final = 200
WARMTH_TINT: Final = np.array([0.35, 0.08, -0.35])
WEATHER_LIGHTNESS: Final = (0.78, 0.62)

type RampOrSet = int | WaterSet


def to_array(colors: Sequence[Color]) -> ColorArray:
    return np.array(colors, dtype=np.uint8).reshape(-1, 3)


def to_colors(array: ColorArray) -> tuple[Color, ...]:
    return tuple((int(red), int(green), int(blue)) for red, green, blue in array)


def to_hsl(colors: ColorArray) -> UnitArray:
    return rgb_to_hsl(colors.astype(np.float64) / CHANNEL_SCALE)


def from_unit(rgb: UnitArray) -> ColorArray:
    return np.clip(np.rint(rgb * CHANNEL_SCALE), 0, CHANNEL_SCALE).astype(np.uint8)


def scale_saturation(saturation: UnitArray, amount: float) -> UnitArray:
    """Raising moves each color the same share of the way to fully vivid, so greys can take on a color too."""
    if amount >= 0:
        return saturation + (1 - saturation) * amount
    return saturation * (1 + amount)


def adjust(colors: ColorArray, adjustment: Adjustment) -> ColorArray:
    """Applies the five sliders to an array of colors shaped ``(count, 3)``."""
    if adjustment.is_neutral:
        return colors.copy()
    hsl = to_hsl(colors)
    hue = (hsl[:, 0] + adjustment.hue / FULL_TURN) % 1
    saturation = scale_saturation(hsl[:, 1], adjustment.saturation / PERCENT_LIMIT)
    lightness = np.clip(hsl[:, 2] + adjustment.lightness / LIGHTNESS_SPAN, 0, 1)
    lightness = np.clip(0.5 + (lightness - 0.5) * (1 + adjustment.contrast / PERCENT_LIMIT), 0, 1)
    rgb = hsl_to_rgb(np.stack([hue, saturation, lightness], axis=-1))
    tinted = rgb + adjustment.warmth * WARMTH_TINT / CHANNEL_SCALE
    return from_unit(np.clip(tinted, 0, 1))


def apply_layer(colors: ColorArray, layer: Layer) -> ColorArray:
    adjusted = adjust(colors, layer.adjustment)
    for position, color in layer.pins.items():
        adjusted[position] = color
    return adjusted


def weather_versions(colors: ColorArray) -> tuple[ColorArray, ColorArray]:
    """Darkens a normal water set into the two bad-weather sets.

    Each step keeps hue and saturation and scales lightness by the share measured across the built-in RCT2
    waters, so made sets look like the game's own.
    """
    hsl = to_hsl(colors)
    darker = []
    for share in WEATHER_LIGHTNESS:
        dimmed = hsl.copy()
        dimmed[:, 2] *= share
        darker.append(from_unit(hsl_to_rgb(dimmed)))
    return darker[0], darker[1]


def resolve_general(start: WaterPalettes, recipe: PaletteRecipe) -> tuple[Color, ...]:
    colors = to_array(start.general)
    editable = list(EDITABLE_POSITIONS)
    colors[editable] = adjust(colors[editable], recipe.whole)
    for ramp, layer in recipe.ramps.items():
        positions = list(ramp_positions(ramp))
        colors[positions] = apply_layer(colors[positions], layer)
    for index, color in recipe.other.items():
        colors[general_position(index)] = color
    return to_colors(colors)


def resolve_water_set(
    sets: tuple[tuple[Color, ...], ...], recipe: PaletteRecipe, layer: Layer
) -> tuple[tuple[Color, ...], ...]:
    normal = apply_layer(adjust(to_array(sets[0]), recipe.whole), layer)
    weather: tuple[ColorArray, ...]
    if recipe.automatic_weather:
        weather = weather_versions(normal)
    else:
        weather = tuple(adjust(adjust(to_array(colors), recipe.whole), layer.adjustment) for colors in sets[1:])
    return to_colors(normal), *(to_colors(colors) for colors in weather)


def resolve(start: WaterPalettes, recipe: PaletteRecipe) -> WaterPalettes:
    """Builds the finished palettes by stacking the recipe's layers on the start palette."""
    return WaterPalettes(
        general=resolve_general(start, recipe),
        waves=resolve_water_set(start.waves, recipe, recipe.waves),
        sparkles=resolve_water_set(start.sparkles, recipe, recipe.sparkles),
        allow_ducks=recipe.allow_ducks,
    )


def layer_of(recipe: PaletteRecipe, target: RampOrSet) -> Layer:
    match target:
        case WaterSet():
            return recipe.water_layer(target)
        case int():
            return recipe.ramps.get(target, UNTOUCHED)


def middle_before_layer(start: WaterPalettes, recipe: PaletteRecipe, target: RampOrSet) -> Color:
    """The middle shade of a ramp or water set once the whole palette's sliders apply, before its own layer."""
    match target:
        case WaterSet():
            color = start.waves[0] if target == WaterSet.WAVES else start.sparkles[0]
            middle = color[MIDDLE_SET_COLOR]
        case int():
            middle = start.general[ramp_positions(target)[MIDDLE_SHADE]]
    return to_colors(adjust(to_array([middle]), recipe.whole))[0]


def limited(value: float, limit: int) -> int:
    return int(np.clip(round(value), -limit, limit))


def base_color_adjustment(start: WaterPalettes, recipe: PaletteRecipe, target: RampOrSet, color: Color) -> Adjustment:
    """Sets a layer's sliders so its middle shade becomes ``color``, keeping its contrast.

    This powers the Base color picker: the result is plain slider values, so the sliders always show the true
    state of the layer.
    """
    contrast = layer_of(recipe, target).adjustment.contrast
    before_hue, before_saturation, before_lightness = to_hsl(to_array([middle_before_layer(start, recipe, target)]))[0]
    target_hue, target_saturation, target_lightness = to_hsl(to_array([color]))[0]
    if target_saturation >= before_saturation:
        room = 1 - before_saturation
        saturation = (target_saturation - before_saturation) / room if room > 0 else 0.0
    else:
        saturation = target_saturation / before_saturation - 1
    factor = 1 + contrast / PERCENT_LIMIT
    lightness = (0.5 + (target_lightness - 0.5) / factor - before_lightness) * LIGHTNESS_SPAN if factor > 0 else 0.0
    return Adjustment(
        hue=limited(((target_hue - before_hue + 0.5) % 1 - 0.5) * FULL_TURN, HUE_LIMIT),
        saturation=limited(saturation * PERCENT_LIMIT, PERCENT_LIMIT),
        lightness=limited(lightness, PERCENT_LIMIT),
        contrast=contrast,
        warmth=0,
    )
