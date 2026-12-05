from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from objectselector.custom_palettes.keys import PALETTE_VERSION, palette_identifier
from objectselector.formats.parkobj.manifest import (
    CUSTOM_SOURCE_GAME,
    NAME_STRING,
    SELECTOR_AUTHOR,
    WRITTEN_LOCALE,
    WrittenManifest,
)
from objectselector.formats.parkobj.writer import write_park_object
from objectselector.graphics.colors import Color
from objectselector.graphics.water_palettes import GENERAL_START, WaterPalettes

WAVE_STARTS: Final = (16, 32, 48)
SPARKLE_STARTS: Final = (80, 96, 112)


class PaletteEntry(BaseModel):
    model_config = ConfigDict(frozen=True)

    index: int
    colours: tuple[str, ...]


class WaterProperties(BaseModel):
    model_config = ConfigDict(frozen=True, serialize_by_alias=True)

    allow_ducks: bool = Field(serialization_alias="allowDucks")
    palettes: dict[str, PaletteEntry]


class WaterManifest(WrittenManifest):
    """The ``object.json`` of the water object exported for a palette of yours."""

    object_type: Literal["water"] = Field(serialization_alias="objectType")
    properties: WaterProperties
    strings: dict[str, dict[str, str]]


def hex_color(color: Color) -> str:
    """Writes a color as ``#RRGGBB``, the only form OpenRCT2 reads; anything else would load as black."""
    red, green, blue = color
    return f"#{red:02X}{green:02X}{blue:02X}"


def palette_entry(start: int, colors: tuple[Color, ...]) -> PaletteEntry:
    return PaletteEntry(index=start, colours=tuple(hex_color(color) for color in colors))


def water_manifest(token: str, name: str, palettes: WaterPalettes) -> WaterManifest:
    """Lists all seven palettes in the order OpenRCT2 loads them: general, then waves and sparkles by weather."""
    entries = {"general": palette_entry(GENERAL_START, palettes.general)}
    entries |= {
        f"waves-{level}": palette_entry(start, palettes.waves[level]) for level, start in enumerate(WAVE_STARTS)
    }
    entries |= {
        f"sparkles-{level}": palette_entry(start, palettes.sparkles[level])
        for level, start in enumerate(SPARKLE_STARTS)
    }
    return WaterManifest(
        identifier=palette_identifier(token),
        authors=(SELECTOR_AUTHOR,),
        version=PALETTE_VERSION,
        source_game=CUSTOM_SOURCE_GAME,
        object_type="water",
        properties=WaterProperties(allow_ducks=palettes.allow_ducks, palettes=entries),
        strings={NAME_STRING: {WRITTEN_LOCALE: name}},
    )


def water_file(token: str, name: str, palettes: WaterPalettes) -> bytes:
    """The ``.parkobj`` that gives a park the palette; it needs no pictures, only its colors."""
    manifest = water_manifest(token, name, palettes).model_dump_json(indent=2).encode("utf-8")
    return write_park_object(manifest, {})
