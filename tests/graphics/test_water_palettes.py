import pytest
from pydantic import ValidationError

from objectselector.graphics.colors import BLACK
from objectselector.graphics.water_palettes import (
    GENERAL_SIZE,
    GENERAL_START,
    SET_SIZE,
    WaterPalettes,
    fill_set,
    place_general,
    standard_color,
)

SETS = ((BLACK,) * SET_SIZE,) * 3


def test_place_general_lays_colors_over_the_standard_palette() -> None:
    general = place_general(GENERAL_START + 1, [(1, 1, 1), None])
    assert general[0] == standard_color(GENERAL_START)
    assert general[1:3] == ((1, 1, 1), BLACK)
    assert general[3] == standard_color(GENERAL_START + 3)


def test_place_general_drops_colors_outside_its_range() -> None:
    general = place_general(GENERAL_START - 1, [(1, 1, 1), (2, 2, 2)])
    assert general[0] == (2, 2, 2)
    assert place_general(GENERAL_START + GENERAL_SIZE, [(3, 3, 3)]) == place_general(GENERAL_START, [])


def test_fill_set_pads_and_trims_to_one_animation_set() -> None:
    assert fill_set([(1, 1, 1), None]) == ((1, 1, 1), BLACK, *(BLACK,) * (SET_SIZE - 2))
    assert len(fill_set([(1, 1, 1)] * (SET_SIZE + 4))) == SET_SIZE


def test_palettes_need_a_full_general_palette() -> None:
    with pytest.raises(ValidationError):
        WaterPalettes(general=(BLACK,), waves=SETS, sparkles=SETS, allow_ducks=False)


def test_palettes_need_three_full_sets() -> None:
    general = place_general(GENERAL_START, [])
    with pytest.raises(ValidationError):
        WaterPalettes(general=general, waves=SETS[:2], sparkles=SETS, allow_ducks=False)
    with pytest.raises(ValidationError):
        WaterPalettes(general=general, waves=SETS, sparkles=((BLACK,),) * 3, allow_ducks=False)
