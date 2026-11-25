from objectselector.catalog.details.model import WaterDetails
from objectselector.catalog.previews.source import PreviewSource
from objectselector.catalog.previews.water import water_views
from objectselector.graphics.palette import STANDARD_PALETTE
from objectselector.objects.types import ObjectType


def palette_color(index: int) -> tuple[int, int, int]:
    red, green, blue = STANDARD_PALETTE[index].tolist()
    return red, green, blue


def test_water_preview_shows_one_band_per_color() -> None:
    details = WaterDetails(kind="water", colors=(palette_color(20), palette_color(30)))
    views = water_views(PreviewSource(object_type=ObjectType.WATER, slots=(), details=details))
    pixels = views[0].sprite.pixels
    assert pixels.shape[1] == 16
    assert palette_color(int(pixels[0, 0])) == palette_color(20)
    assert palette_color(int(pixels[0, 15])) == palette_color(30)


def test_water_without_colors_has_no_preview() -> None:
    details = WaterDetails(kind="water", colors=())
    assert water_views(PreviewSource(object_type=ObjectType.WATER, slots=(), details=details)) == ()
