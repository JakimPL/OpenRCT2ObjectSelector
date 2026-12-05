from typing import Final

from pydantic import JsonValue

from objectselector.catalog.details.model import WaterDetails
from objectselector.formats.dat.reader import LegacyObject
from objectselector.graphics.colors import Color, parse_hex_color
from objectselector.graphics.water_palettes import (
    GENERAL_START,
    WEATHER_LEVELS,
    WaterPalettes,
    fill_set,
    place_general,
)

GENERAL_NAME: Final = "general"
WAVE_NAMES: Final = tuple(f"waves-{level}" for level in range(WEATHER_LEVELS))
SPARKLE_NAMES: Final = tuple(f"sparkles-{level}" for level in range(WEATHER_LEVELS))
ALLOW_DUCKS_KEY: Final = "allowDucks"

GENERAL_IMAGE: Final = 0
FIRST_WAVE_IMAGE: Final = 1
FIRST_SPARKLE_IMAGE: Final = FIRST_WAVE_IMAGE + WEATHER_LEVELS
LEGACY_FLAGS_SLICE: Final = slice(14, 16)
LEGACY_ALLOW_DUCKS: Final = 1


def json_colors(palette: JsonValue) -> list[Color | None]:
    """Reads a palette's ``colours`` list; an entry that isn't a ``#RRGGBB`` string reads as ``None``."""
    colours = palette.get("colours") if isinstance(palette, dict) else None
    if not isinstance(colours, list):
        return []
    return [parse_hex_color(colour) if isinstance(colour, str) else None for colour in colours]


def json_start(palette: JsonValue) -> int:
    index = palette.get("index") if isinstance(palette, dict) else None
    return index if isinstance(index, int) else GENERAL_START


def json_water(properties: dict[str, JsonValue]) -> WaterDetails:
    found = properties.get("palettes")
    palettes = found if isinstance(found, dict) else {}
    general = palettes.get(GENERAL_NAME)
    return WaterDetails(
        kind="water",
        palettes=WaterPalettes(
            general=place_general(json_start(general), json_colors(general)),
            waves=tuple(fill_set(json_colors(palettes.get(name))) for name in WAVE_NAMES),
            sparkles=tuple(fill_set(json_colors(palettes.get(name))) for name in SPARKLE_NAMES),
            allow_ducks=properties.get(ALLOW_DUCKS_KEY) is True,
        ),
    )


def legacy_water(legacy: LegacyObject) -> WaterDetails:
    """Reads the seven palette images of a DAT water object, in the order OpenRCT2 loads them."""
    images = legacy.images
    general_start = images.elements[GENERAL_IMAGE].x_offset if len(images) > GENERAL_IMAGE else GENERAL_START
    flags = int.from_bytes(legacy.header.raw[LEGACY_FLAGS_SLICE], "little")
    return WaterDetails(
        kind="water",
        palettes=WaterPalettes(
            general=place_general(general_start, images.palette_colors(GENERAL_IMAGE)),
            waves=tuple(fill_set(images.palette_colors(FIRST_WAVE_IMAGE + level)) for level in range(WEATHER_LEVELS)),
            sparkles=tuple(
                fill_set(images.palette_colors(FIRST_SPARKLE_IMAGE + level)) for level in range(WEATHER_LEVELS)
            ),
            allow_ducks=bool(flags & LEGACY_ALLOW_DUCKS),
        ),
    )
