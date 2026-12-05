from objectselector.catalog.details.model import WaterDetails
from objectselector.catalog.previews.source import PreviewSource
from objectselector.catalog.previews.water import swatch, water_views
from objectselector.graphics.colors import BLACK, Color
from objectselector.graphics.palette import STANDARD_PALETTE
from objectselector.graphics.water_palettes import GENERAL_START, SET_SIZE, WaterPalettes, place_general
from objectselector.objects.types import ObjectType


def palette_color(index: int) -> Color:
    red, green, blue = STANDARD_PALETTE[index].tolist()
    return red, green, blue


def test_water_preview_shows_one_band_per_wave_color() -> None:
    waves = (palette_color(20),) * 7 + (palette_color(30),) * (SET_SIZE - 7)
    sets = (waves, (BLACK,) * SET_SIZE, (BLACK,) * SET_SIZE)
    palettes = WaterPalettes(general=place_general(GENERAL_START, []), waves=sets, sparkles=sets, allow_ducks=False)
    views = water_views(
        PreviewSource(object_type=ObjectType.WATER, slots=(), details=WaterDetails(kind="water", palettes=palettes))
    )
    pixels = views[0].sprite.pixels
    assert pixels.shape[1] == SET_SIZE * 8
    assert palette_color(int(pixels[0, 0])) == palette_color(20)
    assert palette_color(int(pixels[0, -1])) == palette_color(30)


def test_water_without_details_has_no_preview() -> None:
    assert water_views(PreviewSource(object_type=ObjectType.WATER, slots=(), details=None)) == ()
    assert swatch(()).pixels.size == 0
