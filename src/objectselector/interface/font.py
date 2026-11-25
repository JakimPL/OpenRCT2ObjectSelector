import io
from typing import Final

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph as OutlineGlyph

from objectselector.interface.glyphs import Glyph

UNITS_PER_PIXEL: Final = 100
EM_ROWS: Final = 10
BASELINE_ROW: Final = 9
LINE_ROWS: Final = 12
MISSING_GLYPH_NAME: Final = ".notdef"
MISSING_GLYPH_ADVANCE: Final = 5
STYLE_NAME: Final = "Regular"


def glyph_name(codepoint: int) -> str:
    return f"u{codepoint:04X}"


def outline(glyph: Glyph) -> OutlineGlyph:
    """Draws every pixel run as a rectangle, so the font keeps hard pixel edges at any whole-number size."""
    pen = TTGlyphPen(None)
    for run in glyph.runs:
        left = run.start * UNITS_PER_PIXEL
        right = run.end * UNITS_PER_PIXEL
        top = (BASELINE_ROW - run.row) * UNITS_PER_PIXEL
        bottom = top - UNITS_PER_PIXEL
        pen.moveTo((left, bottom))
        pen.lineTo((left, top))
        pen.lineTo((right, top))
        pen.lineTo((right, bottom))
        pen.closePath()
    return pen.glyph()


def build_font(glyphs: list[Glyph], *, family_name: str) -> bytes:
    """Builds a TrueType font from game glyphs.

    One game pixel is a tenth of the em, so a font size of ten times the pixel size reproduces the game's text.
    """
    names = [glyph_name(glyph.codepoint) for glyph in glyphs]
    outlines = {name: outline(glyph) for name, glyph in zip(names, glyphs)}
    outlines[MISSING_GLYPH_NAME] = TTGlyphPen(None).glyph()
    metrics = {name: (glyph.advance * UNITS_PER_PIXEL, 0) for name, glyph in zip(names, glyphs)}
    metrics[MISSING_GLYPH_NAME] = (MISSING_GLYPH_ADVANCE * UNITS_PER_PIXEL, 0)
    ascent = BASELINE_ROW * UNITS_PER_PIXEL
    descent = (LINE_ROWS - BASELINE_ROW) * UNITS_PER_PIXEL

    builder = FontBuilder(unitsPerEm=EM_ROWS * UNITS_PER_PIXEL, isTTF=True)
    builder.setupGlyphOrder([MISSING_GLYPH_NAME, *names])
    builder.setupCharacterMap({glyph.codepoint: name for name, glyph in zip(names, glyphs)})
    builder.setupGlyf(outlines)
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=ascent, descent=-descent)
    builder.setupNameTable({"familyName": family_name, "styleName": STYLE_NAME})
    builder.setupOS2(
        sTypoAscender=ascent, sTypoDescender=-descent, sTypoLineGap=0, usWinAscent=ascent, usWinDescent=descent
    )
    builder.setupPost()
    buffer = io.BytesIO()
    builder.save(buffer)
    return buffer.getvalue()
