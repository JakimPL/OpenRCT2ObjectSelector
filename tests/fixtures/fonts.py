import pytest

from objectselector.interface.glyphs import MINIMUM_GLYPHS_PER_STYLE, STYLE_BLOCK_COUNT, FontStyle
from tests.builders import RawImage, raw_image_table

BLANK_GLYPH = RawImage(width=1, height=1, pixels=bytes([0]), x_offset=0, y_offset=0)
LETTER_GLYPH = RawImage(width=3, height=2, pixels=bytes([2, 1, 1, 0, 1, 3]), x_offset=1, y_offset=4)
ACCENTED_GLYPH = RawImage(width=2, height=1, pixels=bytes([1, 1]), x_offset=0, y_offset=0)
LETTER_OFFSET = ord("A") - 32
ACCENTED_CODEPOINT = 0x0104
ACCENTED_OFFSET = 127


def font_file(glyphs_per_style: int) -> bytes:
    images = [BLANK_GLYPH] * (STYLE_BLOCK_COUNT * glyphs_per_style)
    first = FontStyle.MEDIUM.block * glyphs_per_style
    images[first + LETTER_OFFSET] = LETTER_GLYPH
    images[first + ACCENTED_OFFSET] = ACCENTED_GLYPH
    return raw_image_table(images)


@pytest.fixture
def font_file_bytes() -> bytes:
    """A font file whose medium style draws "A" and "Ą" and leaves every other glyph blank."""
    return font_file(MINIMUM_GLYPHS_PER_STYLE)


@pytest.fixture
def grown_font_file_bytes() -> bytes:
    """The same font from a game release that appended one more glyph to every style."""
    return font_file(MINIMUM_GLYPHS_PER_STYLE + 1)
