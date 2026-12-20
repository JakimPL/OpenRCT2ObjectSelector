from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from objectselector.graphics.gx import GxArchive
from objectselector.graphics.sprite import Sprite
from objectselector.interface.codepoints import glyph_offsets

MINIMUM_GLYPHS_PER_STYLE: Final = 341
FILL_INDEX: Final = 1


class FontStyle(StrEnum):
    """The game font styles the editor uses; each owns one block of glyphs in the font file."""

    SMALL = "small"
    MEDIUM = "medium"

    @property
    def block(self) -> int:
        match self:
            case FontStyle.SMALL:
                return 0
            case FontStyle.MEDIUM:
                return 1


STYLE_BLOCK_COUNT: Final = 3


@dataclass(frozen=True)
class PixelRun:
    """A horizontal strip of filled pixels, in game pixels from the glyph's top-left anchor."""

    row: int
    start: int
    end: int


@dataclass(frozen=True)
class Glyph:
    codepoint: int
    runs: tuple[PixelRun, ...]
    advance: int


def glyphs_per_style(archive: GxArchive) -> int:
    """The size of one style's glyph block; it grows when a game release adds characters to its font."""
    return len(archive) // STYLE_BLOCK_COUNT


def has_font_layout(archive: GxArchive) -> bool:
    """Tells whether the archive splits into equal glyph blocks, one per font style, that hold every mapped glyph."""
    return len(archive) % STYLE_BLOCK_COUNT == 0 and glyphs_per_style(archive) >= MINIMUM_GLYPHS_PER_STYLE


def fill_runs(sprite: Sprite) -> tuple[PixelRun, ...]:
    """Collects the body pixels of a glyph; its outline pixels belong to the game's text shadow."""
    runs: list[PixelRun] = []
    for row in range(sprite.height):
        start: int | None = None
        for column in range(sprite.width + 1):
            filled = column < sprite.width and int(sprite.pixels[row, column]) == FILL_INDEX
            if filled and start is None:
                start = column
            elif not filled and start is not None:
                runs.append(
                    PixelRun(row=sprite.y_offset + row, start=sprite.x_offset + start, end=sprite.x_offset + column)
                )
                start = None
    return tuple(runs)


def glyph_advance(sprite: Sprite) -> int:
    """The distance to the next character, computed the way OpenRCT2 measures its sprite font."""
    return max(sprite.width + 2 * sprite.x_offset - 1, 0)


def read_glyphs(archive: GxArchive, style: FontStyle) -> list[Glyph]:
    """Reads one style of the game font as drawable glyphs, one per supported character."""
    first = style.block * glyphs_per_style(archive)
    glyphs: list[Glyph] = []
    for codepoint, offset in sorted(glyph_offsets().items()):
        sprite = archive.sprite(first + offset)
        glyphs.append(Glyph(codepoint=codepoint, runs=fill_runs(sprite), advance=glyph_advance(sprite)))
    return glyphs
