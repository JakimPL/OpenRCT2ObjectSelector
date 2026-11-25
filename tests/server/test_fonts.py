from pathlib import Path

from objectselector.interface.glyphs import FontStyle
from objectselector.server.fonts import FontProvider
from tests.builders import raw_image_table
from tests.fixtures.fonts import BLANK_GLYPH


def test_builds_a_font_from_the_installation(tmp_path: Path, font_file_bytes: bytes) -> None:
    fonts_file = tmp_path / "fonts.dat"
    fonts_file.write_bytes(font_file_bytes)
    font = FontProvider(fonts_file).font(FontStyle.MEDIUM)
    assert font is not None and font.startswith(b"\x00\x01\x00\x00")


def test_missing_font_file_gives_no_font(tmp_path: Path) -> None:
    assert FontProvider(tmp_path / "fonts.dat").font(FontStyle.MEDIUM) is None


def test_unexpected_font_file_gives_no_font(tmp_path: Path) -> None:
    fonts_file = tmp_path / "fonts.dat"
    fonts_file.write_bytes(raw_image_table([BLANK_GLYPH]))
    assert FontProvider(fonts_file).font(FontStyle.SMALL) is None
