from objectselector.custom_palettes.ramps import EDITABLE_POSITIONS, OTHER_INDICES, general_position, ramp_positions
from objectselector.graphics.water_palettes import GENERAL_SIZE


def test_ramps_cover_the_start_of_the_general_palette_in_order() -> None:
    assert ramp_positions(0) == range(0, 12)
    assert ramp_positions(17) == range(204, 216)


def test_game_overwritten_colors_are_left_out_of_editing() -> None:
    editable = set(EDITABLE_POSITIONS)
    assert general_position(229) in editable
    assert general_position(230) not in editable
    assert general_position(239) not in editable
    assert general_position(242) in editable
    assert general_position(243) not in editable
    assert len(editable) == GENERAL_SIZE - 13


def test_other_colors_are_editable() -> None:
    assert {general_position(index) for index in OTHER_INDICES} <= set(EDITABLE_POSITIONS)
