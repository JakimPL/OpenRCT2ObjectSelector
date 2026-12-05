from typing import Final

import numpy as np

from objectselector.catalog.details.model import WaterDetails
from objectselector.catalog.previews.source import BuiltView, PreviewSource, built, visible
from objectselector.catalog.record import ViewRole
from objectselector.graphics.colors import Color
from objectselector.graphics.importer import pack_colors, palette_indices_for
from objectselector.graphics.sprite import Sprite, empty_sprite

BAND_WIDTH: Final = 8
SWATCH_HEIGHT: Final = 40
NORMAL_WEATHER: Final = 0


def swatch(colors: tuple[Color, ...]) -> Sprite:
    """Paints the water colors as vertical bands, each matched to the closest color of the game palette."""
    if not colors:
        return empty_sprite()
    indices = palette_indices_for(pack_colors(np.array(colors, dtype=np.uint8)))
    row = np.repeat(indices, BAND_WIDTH)
    return Sprite(pixels=np.tile(row, (SWATCH_HEIGHT, 1)), x_offset=0, y_offset=0)


def water_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    details = source.details
    colors = details.palettes.waves[NORMAL_WEATHER] if isinstance(details, WaterDetails) else ()
    return visible((built(ViewRole.PREVIEW, swatch(colors)),))
