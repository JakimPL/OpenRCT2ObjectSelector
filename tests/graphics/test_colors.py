import pytest

from objectselector.graphics.colors import Color, parse_hex_color


@pytest.mark.parametrize(
    ("text", "color"),
    [("#102030", (16, 32, 48)), ("#ffFFff", (255, 255, 255)), ("#000000", (0, 0, 0))],
)
def test_hex_colors_are_read(text: str, color: Color) -> None:
    assert parse_hex_color(text) == color


@pytest.mark.parametrize("text", ["blue", "#12345", "#1234567", "102030", "#12345G", ""])
def test_other_forms_are_unreadable(text: str) -> None:
    assert parse_hex_color(text) is None
