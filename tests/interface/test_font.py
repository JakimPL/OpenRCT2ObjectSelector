import io

from fontTools.ttLib import TTFont

from objectselector.interface.font import BASELINE_ROW, UNITS_PER_PIXEL, build_font, glyph_name
from objectselector.interface.glyphs import Glyph, PixelRun

LETTER = Glyph(codepoint=ord("A"), runs=(PixelRun(row=4, start=2, end=4),), advance=4)
SPACE = Glyph(codepoint=ord(" "), runs=(), advance=2)


def test_built_font_maps_characters_to_pixel_outlines() -> None:
    font = TTFont(io.BytesIO(build_font([SPACE, LETTER], family_name="Test")))
    name = glyph_name(LETTER.codepoint)
    assert font.getBestCmap() == {ord(" "): glyph_name(SPACE.codepoint), ord("A"): name}
    assert font["hmtx"][name][0] == LETTER.advance * UNITS_PER_PIXEL
    outline = font["glyf"][name]
    top = (BASELINE_ROW - 4) * UNITS_PER_PIXEL
    assert (outline.xMin, outline.yMin, outline.xMax, outline.yMax) == (
        2 * UNITS_PER_PIXEL,
        top - UNITS_PER_PIXEL,
        4 * UNITS_PER_PIXEL,
        top,
    )


def test_one_game_pixel_is_a_tenth_of_the_em() -> None:
    font = TTFont(io.BytesIO(build_font([SPACE], family_name="Test")))
    assert font["head"].unitsPerEm == 10 * UNITS_PER_PIXEL
