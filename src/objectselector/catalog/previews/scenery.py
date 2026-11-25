from typing import Final

from objectselector.catalog.details.model import LargeSceneryDetails, TileOffset
from objectselector.catalog.previews.generic import indexed_views
from objectselector.catalog.previews.source import BuiltView, PreviewSource
from objectselector.catalog.record import ObjectView, ViewRole
from objectselector.graphics.canvas import Placement, compose
from objectselector.graphics.sprite import Sprite

ROTATIONS: Final = (0, 1, 2, 3)
THUMBNAIL_IMAGES: Final = (0, 1, 2, 3)
FIRST_TILE_IMAGE: Final = 4
IMAGES_PER_TILE: Final = 4


def rotated(tile: TileOffset, rotation: int) -> tuple[int, int]:
    """Turns a tile's position around the object's origin by quarter turns, as placing a rotated object does."""
    match rotation:
        case 1:
            return tile.y, -tile.x
        case 2:
            return -tile.x, -tile.y
        case 3:
            return -tile.y, tile.x
        case _:
            return tile.x, tile.y


def assembled(source: PreviewSource, tiles: tuple[TileOffset, ...], rotation: int) -> Sprite:
    """Draws every tile of a large scenery object where the game would, far tiles first."""
    pieces: list[tuple[tuple[int, int], Placement]] = []
    for number, tile in enumerate(tiles):
        x, y = rotated(tile, rotation)
        sprite = source.sprite(FIRST_TILE_IMAGE + number * IMAGES_PER_TILE + rotation)
        pieces.append(((x + y, tile.z), Placement(sprite, y - x, (x + y) // 2 - tile.z)))
    pieces.sort(key=lambda piece: piece[0])
    return compose(tuple(placement for _, placement in pieces), None)


def large_scenery_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    """Shows a large scenery object whole in its four rotations.

    Objects whose tiles are unknown or have no pictures show the small pictures the game uses in its scenery
    window.
    """
    details = source.details
    tiles = details.tiles if isinstance(details, LargeSceneryDetails) else ()
    whole = [assembled(source, tiles, rotation) for rotation in ROTATIONS] if tiles else []
    if not whole or all(sprite.is_empty for sprite in whole):
        return indexed_views(ViewRole.ROTATION, THUMBNAIL_IMAGES)(source)
    return tuple(
        BuiltView(view=ObjectView(role=ViewRole.ROTATION, number=rotation + 1), sprite=sprite)
        for rotation, sprite in zip(ROTATIONS, whole, strict=True)
    )
