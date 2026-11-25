import numpy as np
from PIL import Image

from objectselector.graphics.importer import CropBox, import_image, quantize
from objectselector.graphics.palette import STANDARD_PALETTE

WHOLE_IMAGE = CropBox(x=0, y=0, width=0, height=0)


def rgba_pixel(index: int, alpha: int) -> list[int]:
    red, green, blue = (int(channel) for channel in STANDARD_PALETTE[index])
    return [red, green, blue, alpha]


def test_exact_colors_map_to_their_index() -> None:
    rgba = np.array([[rgba_pixel(20, 255), rgba_pixel(250, 255)]], dtype=np.uint8)
    np.testing.assert_array_equal(quantize(rgba), [[20, 250]])


def test_translucent_pixels_become_transparent() -> None:
    rgba = np.array([[rgba_pixel(20, 100)]], dtype=np.uint8)
    np.testing.assert_array_equal(quantize(rgba), [[0]])


def test_other_colors_use_the_nearest_changeable_index() -> None:
    near_twenty = [int(channel) + 1 for channel in STANDARD_PALETTE[20]] + [255]
    rgba = np.array([[near_twenty]], dtype=np.uint8)
    assert int(quantize(rgba)[0, 0]) == 20


def test_crop_selects_part_of_a_sheet() -> None:
    sheet = Image.fromarray(np.array([[rgba_pixel(20, 255), rgba_pixel(30, 255)]], dtype=np.uint8), mode="RGBA")
    pixels = import_image(sheet, CropBox(x=1, y=0, width=1, height=1), keep_palette=False)
    np.testing.assert_array_equal(pixels, [[30]])


def test_keep_palette_uses_stored_indices() -> None:
    paletted = Image.fromarray(np.array([[3, 200]], dtype=np.uint8), mode="P")
    np.testing.assert_array_equal(import_image(paletted, WHOLE_IMAGE, keep_palette=True), [[3, 200]])
