from typing import Final

import numpy as np
import numpy.typing as npt

type UnitArray = npt.NDArray[np.float64]

HUE_SECTORS: Final = 6
HUE_STEPS: Final = 12
CHANNEL_OFFSETS: Final = (0, 8, 4)


def rgb_to_hsl(rgb: UnitArray) -> UnitArray:
    """Turns red, green and blue values from 0 to 1 into hue, saturation and lightness, each from 0 to 1.

    The last axis holds the three channels. Greys get hue 0, so a hue shift on a grey starts from red.
    """
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    maximum = rgb.max(axis=-1)
    minimum = rgb.min(axis=-1)
    lightness = (maximum + minimum) / 2
    chroma = maximum - minimum
    spread = 1 - np.abs(2 * lightness - 1)
    saturation = np.divide(chroma, spread, out=np.zeros_like(chroma), where=spread > 0)
    safe_chroma = np.where(chroma > 0, chroma, 1)
    sector = np.where(
        maximum == red,
        ((green - blue) / safe_chroma) % HUE_SECTORS,
        np.where(maximum == green, (blue - red) / safe_chroma + 2, (red - green) / safe_chroma + 4),
    )
    hue = np.where(chroma > 0, sector / HUE_SECTORS, 0.0)
    return np.stack([hue, np.clip(saturation, 0, 1), lightness], axis=-1)


def hsl_to_rgb(hsl: UnitArray) -> UnitArray:
    """Turns hue, saturation and lightness from 0 to 1 back into red, green and blue values from 0 to 1."""
    hue, saturation, lightness = hsl[..., 0], hsl[..., 1], hsl[..., 2]
    amplitude = saturation * np.minimum(lightness, 1 - lightness)
    channels = []
    for offset in CHANNEL_OFFSETS:
        step = (offset + hue * HUE_STEPS) % HUE_STEPS
        channels.append(lightness - amplitude * np.clip(np.minimum(step - 3, 9 - step), -1, 1))
    return np.stack(channels, axis=-1)
