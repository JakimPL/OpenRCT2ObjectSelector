from objectselector.graphics.gx import read_gx
from objectselector.interface.glyphs import (
    MINIMUM_GLYPHS_PER_STYLE,
    STYLE_BLOCK_COUNT,
    FontStyle,
    Glyph,
    PixelRun,
    has_font_layout,
    read_glyphs,
)
from tests.builders import raw_image_table
from tests.fixtures.fonts import ACCENTED_CODEPOINT, BLANK_GLYPH


def glyph_for(glyphs: list[Glyph], codepoint: int) -> Glyph:
    return next(glyph for glyph in glyphs if glyph.codepoint == codepoint)


def test_reads_fill_pixels_as_runs_from_the_anchor(font_file_bytes: bytes) -> None:
    letter = glyph_for(read_glyphs(read_gx(font_file_bytes), FontStyle.MEDIUM), ord("A"))
    assert letter.runs == (PixelRun(row=4, start=2, end=4), PixelRun(row=5, start=2, end=3))
    assert letter.advance == 4


def test_extended_characters_use_their_mapped_glyph(font_file_bytes: bytes) -> None:
    accented = glyph_for(read_glyphs(read_gx(font_file_bytes), FontStyle.MEDIUM), ACCENTED_CODEPOINT)
    assert accented.runs == (PixelRun(row=0, start=0, end=2),)


def test_block_size_follows_the_font_file(grown_font_file_bytes: bytes) -> None:
    letter = glyph_for(read_glyphs(read_gx(grown_font_file_bytes), FontStyle.MEDIUM), ord("A"))
    assert letter.runs == (PixelRun(row=4, start=2, end=4), PixelRun(row=5, start=2, end=3))


def test_each_style_reads_its_own_block(font_file_bytes: bytes) -> None:
    letter = glyph_for(read_glyphs(read_gx(font_file_bytes), FontStyle.SMALL), ord("A"))
    assert letter.runs == ()
    assert letter.advance == 0


def test_font_layout_needs_every_style_block(font_file_bytes: bytes, grown_font_file_bytes: bytes) -> None:
    assert has_font_layout(read_gx(font_file_bytes))
    assert has_font_layout(read_gx(grown_font_file_bytes))
    assert not has_font_layout(read_gx(raw_image_table([BLANK_GLYPH])))


def test_font_layout_needs_equal_style_blocks() -> None:
    assert not has_font_layout(
        read_gx(raw_image_table([BLANK_GLYPH] * (STYLE_BLOCK_COUNT * MINIMUM_GLYPHS_PER_STYLE + 1)))
    )
