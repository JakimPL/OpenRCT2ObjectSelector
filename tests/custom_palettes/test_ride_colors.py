import pytest

from objectselector.custom_palettes.ride_colors import (
    HIDDEN_COLORS,
    ORIGINAL_COUNT,
    WING_COLUMNS,
    RideColorTable,
    middle_hsl,
    ride_color_table,
)
from objectselector.graphics.color_maps import COLOR_COUNT, ColorMap
from objectselector.graphics.palette import FIRST_RAMP_INDEX, RAMP_COUNT, SHADES_PER_RAMP


def ramp_map(color: int) -> ColorMap:
    """Gives each color the shades of one ramp, cycling through ramps, with a lighter or darker middle shade."""
    start = FIRST_RAMP_INDEX + (color % RAMP_COUNT) * SHADES_PER_RAMP
    shades = list(range(start, start + SHADES_PER_RAMP))
    shades[6] = start + 2 + color % 9
    return tuple(shades)


@pytest.fixture
def table() -> RideColorTable:
    return ride_color_table(tuple(ramp_map(color) for color in range(COLOR_COUNT)))


def test_the_original_colors_keep_the_game_order(table: RideColorTable) -> None:
    assert [item.color for item in table.original] == list(range(ORIGINAL_COUNT))
    assert table.original[13].identifier == "mossGreen"


def test_the_added_colors_fill_both_wings_once(table: RideColorTable) -> None:
    added = [item.color for item in (*table.left, *table.right)]
    assert len(table.left) == len(table.right) == 20
    assert sorted(added) == [color for color in range(ORIGINAL_COUNT, COLOR_COUNT) if color not in HIDDEN_COLORS]


def test_each_wing_column_darkens_downward(table: RideColorTable) -> None:
    for wing in (table.left, table.right):
        for column in range(WING_COLUMNS):
            lightness = [middle_hsl(item.shades)[2] for item in wing[column::WING_COLUMNS]]
            assert lightness == sorted(lightness, reverse=True)
