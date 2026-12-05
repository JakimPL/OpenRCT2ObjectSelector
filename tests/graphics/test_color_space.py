import numpy as np

from objectselector.graphics.color_space import hsl_to_rgb, rgb_to_hsl


def test_known_colors_have_known_hues() -> None:
    hsl = rgb_to_hsl(np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [0.5, 0.5, 0.5]]))
    np.testing.assert_allclose(hsl[:, 0], [0, 1 / 3, 2 / 3, 0])
    np.testing.assert_allclose(hsl[:, 1], [1, 1, 1, 0])
    np.testing.assert_allclose(hsl[:, 2], [0.5, 0.5, 0.5, 0.5])


def test_conversion_round_trips() -> None:
    rgb = np.random.default_rng(3).random((200, 3))
    np.testing.assert_allclose(hsl_to_rgb(rgb_to_hsl(rgb)), rgb, atol=1e-9)


def test_white_and_black_stay_grey() -> None:
    hsl = rgb_to_hsl(np.array([[1.0, 1.0, 1.0], [0.0, 0.0, 0.0]]))
    np.testing.assert_allclose(hsl[:, 1], [0, 0])
    np.testing.assert_allclose(hsl_to_rgb(hsl), [[1, 1, 1], [0, 0, 0]])
