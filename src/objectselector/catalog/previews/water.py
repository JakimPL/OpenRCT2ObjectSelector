from typing import Final

import numpy as np

from objectselector.catalog.details.model import WaterDetails
from objectselector.catalog.previews.source import BuiltView, PreviewSource, built, visible
from objectselector.catalog.record import ViewRole
from objectselector.graphics.importer import pack_colors, palette_indices_for
from objectselector.graphics.sprite import Sprite, empty_sprite

BAND_WIDTH: Final = 8
SWATCH_HEIGHT: Final = 40


def swatch(colors: tuple[tuple[int, int, int], ...]) -> Sprite:
    """Paints the water colors as vertical bands, each matched to the closest color of the game palette."""
    if not colors:
        return empty_sprite()
    indices = palette_indices_for(pack_colors(np.array(colors, dtype=np.uint8)))
    row = np.repeat(indices, BAND_WIDTH)
    return Sprite(pixels=np.tile(row, (SWATCH_HEIGHT, 1)), x_offset=0, y_offset=0)


def water_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    details = source.details
    colors = details.colors if isinstance(details, WaterDetails) else ()
    return visible((built(ViewRole.PREVIEW, swatch(colors)),))
