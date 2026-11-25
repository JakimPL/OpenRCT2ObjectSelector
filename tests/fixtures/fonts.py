import pytest

from objectselector.interface.glyphs import GLYPHS_PER_STYLE, STYLE_BLOCK_COUNT, FontStyle
from tests.builders import RawImage, raw_image_table

BLANK_GLYPH = RawImage(width=1, height=1, pixels=bytes([0]), x_offset=0, y_offset=0)
LETTER_GLYPH = RawImage(width=3, height=2, pixels=bytes([2, 1, 1, 0, 1, 3]), x_offset=1, y_offset=4)
ACCENTED_GLYPH = RawImage(width=2, height=1, pixels=bytes([1, 1]), x_offset=0, y_offset=0)
LETTER_OFFSET = ord("A") - 32
ACCENTED_CODEPOINT = 0x0104
ACCENTED_OFFSET = 127


@pytest.fixture
def font_file_bytes() -> bytes:
    """A font file whose medium style draws "A" and "Ą" and leaves every other glyph blank."""
    images = [BLANK_GLYPH] * (STYLE_BLOCK_COUNT * GLYPHS_PER_STYLE)
    first = FontStyle.MEDIUM.block * GLYPHS_PER_STYLE
    images[first + LETTER_OFFSET] = LETTER_GLYPH
    images[first + ACCENTED_OFFSET] = ACCENTED_GLYPH
    return raw_image_table(images)
