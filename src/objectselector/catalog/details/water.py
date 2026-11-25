from typing import Final

from pydantic import JsonValue

from objectselector.catalog.details.model import WaterDetails
from objectselector.formats.dat.reader import LegacyObject

WAVE_PALETTE_NAME: Final = "waves-0"
WAVE_PALETTE_IMAGE: Final = 1
HEX_DIGITS: Final = frozenset("0123456789abcdefABCDEF")
HEX_COLOR_LENGTH: Final = 7


def parse_hex_color(text: JsonValue) -> tuple[int, int, int] | None:
    """Reads a color written as ``#RRGGBB``."""
    if not isinstance(text, str) or len(text) != HEX_COLOR_LENGTH or not text.startswith("#"):
        return None
    if not set(text[1:]) <= HEX_DIGITS:
        return None
    value = int(text[1:], 16)
    return (value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF


def json_water(properties: dict[str, JsonValue]) -> WaterDetails:
    palettes = properties.get("palettes")
    palette = palettes.get(WAVE_PALETTE_NAME) if isinstance(palettes, dict) else None
    colours = palette.get("colours") if isinstance(palette, dict) else None
    parsed = [parse_hex_color(colour) for colour in colours] if isinstance(colours, list) else []
    return WaterDetails(kind="water", colors=tuple(color for color in parsed if color is not None))


def legacy_water(legacy: LegacyObject) -> WaterDetails:
    return WaterDetails(kind="water", colors=legacy.images.palette_colors(WAVE_PALETTE_IMAGE))
