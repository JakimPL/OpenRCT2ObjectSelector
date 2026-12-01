import math
from dataclasses import dataclass
from typing import Final

import numpy as np

from objectselector.graphics.palette import PRIMARY_REMAP_START, TRANSPARENT_INDEX, IndexArray
from objectselector.graphics.sprite import Sprite

TAB_WIDTH: Final = 31
TAB_HEIGHT: Final = 27
PICTURE_LEFT: Final = 2
PICTURE_TOP: Final = 2
PICTURE_WIDTH: Final = 27
PICTURE_HEIGHT: Final = 24


@dataclass(frozen=True)
class TabShades:
    """Shades of the window's color a scenery tab is drawn in, counted from the start of the remap range.

    The game repaints this range in each window's color, so the tab matches the scenery window it sits in.
    """

    edge: int
    right_edge: int
    background: int
    corner: int
    seam: int | None

    def index(self, shade: int) -> int:
        return PRIMARY_REMAP_START + shade


NORMAL_TAB: Final = TabShades(edge=8, right_edge=4, background=6, corner=7, seam=9)
SELECTED_TAB: Final = TabShades(edge=9, right_edge=5, background=7, corner=8, seam=None)


def tab_frame(shades: TabShades) -> IndexArray:
    """An empty tab in the shape of the game's own: cut top corners, a lit top and left edge, a dark right edge.

    A tab with a seam closes its bottom row; a selected tab has none, so it joins the window below it.
    """
    pixels = np.full((TAB_HEIGHT, TAB_WIDTH), shades.index(shades.background), dtype=np.uint8)
    edge = shades.index(shades.edge)
    pixels[0, :] = TRANSPARENT_INDEX
    pixels[0, 2 : TAB_WIDTH - 2] = edge
    pixels[1, 0] = TRANSPARENT_INDEX
    pixels[1, 1] = edge
    pixels[1, TAB_WIDTH - 2] = shades.index(shades.corner)
    pixels[1, TAB_WIDTH - 1] = TRANSPARENT_INDEX
    pixels[2:, 0] = edge
    pixels[2:, TAB_WIDTH - 1] = shades.index(shades.right_edge)
    if shades.seam is not None:
        pixels[TAB_HEIGHT - 1, :] = shades.index(shades.seam)
    else:
        pixels[TAB_HEIGHT - 1, TAB_WIDTH - 1] = shades.index(shades.background)
    return pixels


def trimmed(pixels: IndexArray) -> IndexArray:
    """The smallest rectangle holding every visible pixel; an empty picture stays empty."""
    rows = np.flatnonzero(np.any(pixels != TRANSPARENT_INDEX, axis=1))
    columns = np.flatnonzero(np.any(pixels != TRANSPARENT_INDEX, axis=0))
    if rows.size == 0:
        return pixels[:0, :0]
    return pixels[rows[0] : rows[-1] + 1, columns[0] : columns[-1] + 1]


def fit_inside(picture: IndexArray, *, width: int, height: int) -> IndexArray:
    """Shrinks a picture by keeping every n-th pixel until it fits; every color it keeps is one the picture had."""
    if picture.size == 0:
        return picture
    step = max(1, math.ceil(picture.shape[0] / height), math.ceil(picture.shape[1] / width))
    return picture[::step, ::step]


def tab_images(picture: Sprite | None) -> tuple[Sprite, Sprite]:
    """The normal and the selected tab, with ``picture`` centered inside each.

    ``picture`` must hold no pixels in the remap range, or those pixels would take the window's color too.
    """
    content = fit_inside(trimmed(picture.pixels), width=PICTURE_WIDTH, height=PICTURE_HEIGHT) if picture else None
    images: list[Sprite] = []
    for shades in (NORMAL_TAB, SELECTED_TAB):
        pixels = tab_frame(shades)
        if content is not None and content.size:
            top = PICTURE_TOP + (PICTURE_HEIGHT - content.shape[0]) // 2
            left = PICTURE_LEFT + (PICTURE_WIDTH - content.shape[1]) // 2
            area = pixels[top : top + content.shape[0], left : left + content.shape[1]]
            area[content != TRANSPARENT_INDEX] = content[content != TRANSPARENT_INDEX]
        images.append(Sprite(pixels=pixels, x_offset=0, y_offset=0))
    return images[0], images[1]
