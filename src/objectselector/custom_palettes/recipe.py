from enum import StrEnum
from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from objectselector.custom_palettes.ramps import OTHER_INDICES, RAMPS, SET_POSITIONS, SHADES
from objectselector.graphics.colors import Color
from objectselector.graphics.water_palettes import WaterPalettes

HUE_LIMIT: Final = 180
PERCENT_LIMIT: Final = 100
CHANNEL_MAXIMUM: Final = 255


class WaterSet(StrEnum):
    """One of the two animated color sets of moving water."""

    WAVES = "waves"
    SPARKLES = "sparkles"


class Adjustment(BaseModel):
    """The five sliders shared by the whole palette, every ramp and both water sets.

    Hue turns colors around the color wheel in degrees. The other four are percentages: saturation and lightness
    move colors toward vivid or grey and toward white or black, contrast spreads shades apart or draws them
    together, and warmth tints toward orange or blue.
    """

    model_config = ConfigDict(frozen=True)

    hue: int = Field(ge=-HUE_LIMIT, le=HUE_LIMIT)
    saturation: int = Field(ge=-PERCENT_LIMIT, le=PERCENT_LIMIT)
    lightness: int = Field(ge=-PERCENT_LIMIT, le=PERCENT_LIMIT)
    contrast: int = Field(ge=-PERCENT_LIMIT, le=PERCENT_LIMIT)
    warmth: int = Field(ge=-PERCENT_LIMIT, le=PERCENT_LIMIT)

    @property
    def is_neutral(self) -> bool:
        return self == NEUTRAL


NEUTRAL: Final = Adjustment(hue=0, saturation=0, lightness=0, contrast=0, warmth=0)


def check_channels(color: Color) -> Color:
    if any(not 0 <= channel <= CHANNEL_MAXIMUM for channel in color):
        raise ValueError(f"color channels run from 0 to {CHANNEL_MAXIMUM}")
    return color


class Layer(BaseModel):
    """The sliders of one ramp or water set, plus the shades the user set by hand.

    ``pins`` maps a shade's position, darkest first, to the color it keeps whatever the sliders do.
    """

    model_config = ConfigDict(frozen=True)

    adjustment: Adjustment
    pins: dict[int, Color]

    @field_validator("pins")
    @classmethod
    def check_pins(cls, pins: dict[int, Color]) -> dict[int, Color]:
        for color in pins.values():
            check_channels(color)
        return pins

    @property
    def is_untouched(self) -> bool:
        return self.adjustment.is_neutral and not self.pins


UNTOUCHED: Final = Layer(adjustment=NEUTRAL, pins={})


class PaletteRecipe(BaseModel):
    """Every edit a palette of yours makes to the palette it started from.

    The colors are built in layers: the start palette, then ``whole``, then the ramp's own layer, then shades set by
    hand. ``other`` holds hand-set colors for the few game colors outside the ramps, keyed by game palette index.
    With ``automatic_weather`` the darker bad-weather water colors follow the normal ones; otherwise the start
    palette's own bad-weather colors take the same slider changes.
    """

    model_config = ConfigDict(frozen=True)

    whole: Adjustment
    ramps: dict[int, Layer]
    other: dict[int, Color]
    waves: Layer
    sparkles: Layer
    automatic_weather: bool
    allow_ducks: bool

    @field_validator("other")
    @classmethod
    def check_other(cls, other: dict[int, Color]) -> dict[int, Color]:
        for index, color in other.items():
            if index not in OTHER_INDICES:
                raise ValueError(f"palette index {index} is outside the other colors")
            check_channels(color)
        return other

    @model_validator(mode="after")
    def check_positions(self) -> Self:
        for ramp, layer in self.ramps.items():
            if ramp not in RAMPS or any(shade not in SHADES for shade in layer.pins):
                raise ValueError(f"ramp {ramp} or one of its shades is out of range")
        for layer in (self.waves, self.sparkles):
            if any(position not in SET_POSITIONS for position in layer.pins):
                raise ValueError("a water color position is out of range")
        return self

    def water_layer(self, water_set: WaterSet) -> Layer:
        match water_set:
            case WaterSet.WAVES:
                return self.waves
            case WaterSet.SPARKLES:
                return self.sparkles


def blank_recipe(start: WaterPalettes) -> PaletteRecipe:
    """A recipe that changes nothing, so the palette looks exactly like the one it starts from."""
    return PaletteRecipe(
        whole=NEUTRAL,
        ramps={},
        other={},
        waves=UNTOUCHED,
        sparkles=UNTOUCHED,
        automatic_weather=False,
        allow_ducks=start.allow_ducks,
    )
