from functools import lru_cache
from pathlib import Path
from typing import Final

from objectselector.graphics.gx import read_gx
from objectselector.interface.font import build_font
from objectselector.interface.glyphs import FontStyle, has_font_layout, read_glyphs

FAMILY_NAMES: Final[dict[FontStyle, str]] = {FontStyle.SMALL: "Park Small", FontStyle.MEDIUM: "Park Medium"}


class FontProvider:
    """Serves the game's own font, built from the font file of the user's OpenRCT2 installation."""

    def __init__(self, fonts_file: Path) -> None:
        self.fonts_file = fonts_file
        self.font = lru_cache(maxsize=len(FontStyle))(self.build)

    def build(self, style: FontStyle) -> bytes | None:
        """Returns the font for a style, or ``None`` when the installation has no usable font file."""
        if not self.fonts_file.is_file():
            return None
        archive = read_gx(self.fonts_file.read_bytes())
        if not has_font_layout(archive):
            return None
        return build_font(read_glyphs(archive, style), family_name=FAMILY_NAMES[style])
