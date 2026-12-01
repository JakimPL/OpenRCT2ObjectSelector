import numpy as np

from objectselector.graphics.palette import PRIMARY_REMAP_START, SHADES_PER_RAMP, TRANSPARENT_INDEX
from objectselector.graphics.sprite import Sprite
from objectselector.graphics.tab_icon import (
    NORMAL_TAB,
    PICTURE_HEIGHT,
    PICTURE_WIDTH,
    SELECTED_TAB,
    TAB_HEIGHT,
    TAB_WIDTH,
    fit_inside,
    tab_frame,
    tab_images,
    trimmed,
)

PICTURE_COLOR = 20


def in_remap_range(pixels: np.ndarray) -> np.ndarray:
    return (pixels >= PRIMARY_REMAP_START) & (pixels < PRIMARY_REMAP_START + SHADES_PER_RAMP)


def picture(height: int, width: int) -> Sprite:
    pixels = np.zeros((height + 4, width + 4), dtype=np.uint8)
    pixels[2 : height + 2, 2 : width + 2] = PICTURE_COLOR
    return Sprite(pixels=pixels, x_offset=-5, y_offset=-9)


def test_frames_take_the_window_colour_and_cut_their_top_corners() -> None:
    for shades in (NORMAL_TAB, SELECTED_TAB):
        frame = tab_frame(shades)
        assert frame.shape == (TAB_HEIGHT, TAB_WIDTH)
        assert frame[0, 0] == frame[0, -1] == frame[1, 0] == frame[1, -1] == TRANSPARENT_INDEX
        visible = frame[frame != TRANSPARENT_INDEX]
        assert np.all(in_remap_range(visible))


def test_the_selected_tab_is_lighter_and_open_at_the_bottom() -> None:
    normal, selected = tab_frame(NORMAL_TAB), tab_frame(SELECTED_TAB)
    assert selected[5, 5] == normal[5, 5] + 1
    assert len(set(normal[-1].tolist())) == 1
    assert selected[-1, 15] == selected[5, 15]


def test_trimming_keeps_only_the_visible_part() -> None:
    assert trimmed(picture(3, 5).pixels).shape == (3, 5)
    assert trimmed(np.zeros((4, 4), dtype=np.uint8)).size == 0


def test_large_pictures_shrink_by_whole_steps() -> None:
    fitted = fit_inside(np.full((100, 40), PICTURE_COLOR, dtype=np.uint8), width=PICTURE_WIDTH, height=PICTURE_HEIGHT)
    assert fitted.shape[0] <= PICTURE_HEIGHT and fitted.shape[1] <= PICTURE_WIDTH
    assert set(np.unique(fitted).tolist()) == {PICTURE_COLOR}


def test_the_picture_sits_centred_in_both_tabs() -> None:
    normal, selected = tab_images(picture(4, 6))
    for tab in (normal, selected):
        rows, columns = np.nonzero(tab.pixels == PICTURE_COLOR)
        assert len(rows) == 24
        assert abs((rows.min() + rows.max()) / 2 - (2 + (PICTURE_HEIGHT - 1) / 2)) <= 1
        assert abs((columns.min() + columns.max()) / 2 - (2 + (PICTURE_WIDTH - 1) / 2)) <= 1
        assert (tab.x_offset, tab.y_offset) == (0, 0)


def test_without_a_picture_the_tabs_are_empty_frames() -> None:
    normal, selected = tab_images(None)
    assert np.array_equal(normal.pixels, tab_frame(NORMAL_TAB))
    assert np.array_equal(selected.pixels, tab_frame(SELECTED_TAB))
