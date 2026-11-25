from typing import Final

from objectselector.catalog.details.model import TerrainSurfaceDetails
from objectselector.catalog.previews.source import BuiltView, PreviewSource, built, visible
from objectselector.catalog.record import ViewRole
from objectselector.graphics.canvas import Placement, Window, compose

ICON: Final = 0
FIRST_IMAGE: Final = 1
SMOOTHING_PATTERN_IMAGES: Final = 6
IMAGES_PER_ENTRY: Final = 19
PREVIEW_WINDOW: Final = Window(left=0, top=0, width=112, height=112)
TILE_ROWS: Final = 8
TILES_PER_ROW: Final = 4
TILE_WIDTH: Final = 64
ROW_HEIGHT: Final = 16
EDGE_FACE: Final = 5


def flat_tile_index(details: TerrainSurfaceDetails) -> int:
    """Finds the flat tile image: smoothing surfaces keep six blending patterns before their image sets."""
    first_entry = FIRST_IMAGE + (SMOOTHING_PATTERN_IMAGES if details.smooths else 0)
    return first_entry + details.preview_entry * IMAGES_PER_ENTRY


def tile_positions() -> list[tuple[int, int]]:
    """Positions that cover the preview window with flat tiles, every other row shifted by half a tile."""
    return [
        (column * TILE_WIDTH - (TILE_WIDTH // 2 if row % 2 == 0 else 0), (row - 1) * ROW_HEIGHT)
        for row in range(TILE_ROWS)
        for column in range(TILES_PER_ROW)
    ]


def surface_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    details = source.details
    if not isinstance(details, TerrainSurfaceDetails):
        return visible((built(ViewRole.PREVIEW, source.sprite(ICON)),))
    tile = source.sprite(flat_tile_index(details))
    patch = compose(tuple(Placement(tile, x, y) for x, y in tile_positions()), PREVIEW_WINDOW)
    return visible((built(ViewRole.PREVIEW, patch), built(ViewRole.ICON, source.sprite(ICON))))


def edge_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    face = source.sprite(FIRST_IMAGE + EDGE_FACE)
    preview = compose((Placement(face, 8, -8), Placement(face, 8, 8)), None)
    return visible((built(ViewRole.PREVIEW, preview), built(ViewRole.ICON, source.sprite(ICON))))
