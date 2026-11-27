import argparse
import logging
from pathlib import Path
from typing import Final

import numpy as np
from numpy.typing import NDArray
from PIL import Image

TOP_COLOR: Final = (0xFF, 0xF3, 0x5F)
RIM_COLOR: Final = (0xF3, 0xCB, 0x1B)
LEFT_COLOR: Final = (0xD7, 0xA7, 0x13)
RIGHT_COLOR: Final = (0xA7, 0x6F, 0x07)
OUTLINE_COLOR: Final = (0x47, 0x1B, 0x00)
PIXEL_ART_SIZES: Final = (16, 24, 32, 48)
SMOOTH_SIZES: Final = (64, 128, 256)
SUPERSAMPLING: Final = 4
DESIGN_SIZE: Final = 32
MARGIN_PER_DESIGN_PIXEL: Final = 0.5
OPAQUE: Final = 255

Mask = NDArray[np.bool_]

logger = logging.getLogger(__name__)


def pixel_centers(size: int, margin: float) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Maps pixel centers onto a unit square, where the cube's outline touches all four sides."""
    span = size - 2 * margin
    coordinates = (np.arange(size, dtype=np.float64) + 0.5 - margin) / span
    across = np.tile(coordinates, (size, 1))
    return across, across.T


def cube_faces(size: int, margin: float) -> tuple[Mask, Mask, Mask]:
    """Splits a 2:1 isometric cube into its top, left and right faces, the way RollerCoaster Tycoon draws boxes."""
    across, down = pixel_centers(size, margin)
    top = np.abs(across - 0.5) / 0.5 + np.abs(down - 0.25) / 0.25 <= 1
    rise = 0.5 * np.minimum(across, 1 - across)
    side = (across >= 0) & (across <= 1) & (down >= 0.25 + rise) & (down <= 0.75 + rise) & ~top
    return top, side & (across < 0.5), side & (across >= 0.5)


def erode(mask: Mask, *, times: int) -> Mask:
    eroded = mask.copy()
    for _ in range(times):
        padded = np.pad(eroded, 1)
        eroded = padded[1:-1, 1:-1] & padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:]
    return eroded


def touches(mask: Mask, neighbor: Mask) -> Mask:
    padded = np.pad(neighbor, 1)
    near = padded[:-2, 1:-1] | padded[2:, 1:-1] | padded[1:-1, :-2] | padded[1:-1, 2:]
    return mask & near


def draw_cube(size: int) -> Image.Image:
    """Draws the cube at ``size`` pixels, with an outline and rim that keep one design pixel wide at any size."""
    design_pixel = size / DESIGN_SIZE
    top, left, right = cube_faces(size, margin=MARGIN_PER_DESIGN_PIXEL * design_pixel)
    shape = top | left | right
    stroke = max(1, round(design_pixel))
    outline = shape & ~erode(shape, times=stroke)
    rim = touches(top, left | right) & ~outline
    pixels = np.zeros((size, size, 4), dtype=np.uint8)
    for mask, color in ((top, TOP_COLOR), (left, LEFT_COLOR), (right, RIGHT_COLOR), (rim, RIM_COLOR)):
        pixels[mask] = (*color, OPAQUE)
    pixels[outline] = (*OUTLINE_COLOR, OPAQUE)
    return Image.fromarray(pixels, mode="RGBA")


def icon_image(size: int) -> Image.Image:
    """Draws small sizes pixel by pixel for crisp edges, and large ones four times bigger, scaled down to smooth them."""
    if size in PIXEL_ART_SIZES:
        return draw_cube(size)
    return draw_cube(size * SUPERSAMPLING).resize((size, size), Image.Resampling.LANCZOS)


def save_icon(path: Path) -> None:
    images = [icon_image(size) for size in (*PIXEL_ART_SIZES, *SMOOTH_SIZES)]
    largest = images[-1]
    largest.save(path, format="ICO", sizes=[image.size for image in images], append_images=images[:-1])


def main() -> None:
    parser = argparse.ArgumentParser(description="Draw the application icon.")
    parser.add_argument("--ico", type=Path, required=True, help="Where to save the Windows icon.")
    parser.add_argument("--png", type=Path, required=True, help="Where to save the page icon.")
    parser.add_argument("--png-size", type=int, required=True, help="The page icon's size in pixels.")
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger.info("Drawing %s", arguments.ico)
    save_icon(arguments.ico)
    logger.info("Drawing %s", arguments.png)
    icon_image(arguments.png_size).save(arguments.png)


if __name__ == "__main__":
    main()
