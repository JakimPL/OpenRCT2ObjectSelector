from dataclasses import dataclass, replace
from typing import Final

from objectselector.objects.types import ObjectType


@dataclass(frozen=True)
class ImageLimits:
    """How far an object's picture may stray from clean pixel art before it is flagged.

    Each limit sits just above what 99 in 100 of OpenRCT2's own objects of that type reach; print those values
    with ``scripts/calibrate_quality.py``. Graininess needs ``noise_minimum_pixels`` to judge, since thin
    sprites have few same-color neighbors.
    """

    tiny_pixels: int
    stray_pixel_rate: float
    animated_color_rate: float
    noise_minimum_pixels: int
    shade_roughness: float
    speckle_rate: float


STANDARD_LIMITS: Final = ImageLimits(
    tiny_pixels=20,
    stray_pixel_rate=0.03,
    animated_color_rate=0.2,
    noise_minimum_pixels=200,
    shade_roughness=2.6,
    speckle_rate=0.8,
)
SPECIAL_LIMITS: Final[dict[ObjectType, ImageLimits]] = {
    ObjectType.STATION: replace(STANDARD_LIMITS, shade_roughness=3.5),
}
UNJUDGED_TYPES: Final = frozenset(
    {
        ObjectType.WATER,
        ObjectType.MUSIC,
        ObjectType.AUDIO,
        ObjectType.CLIMATE,
        ObjectType.PEEP_NAMES,
        ObjectType.PEEP_ANIMATIONS,
        ObjectType.SCENARIO_META,
    }
)


def limits_for(object_type: ObjectType | None) -> ImageLimits | None:
    """The limits for a type, or ``None`` for types whose pictures are color tables, icons or figures."""
    if object_type is None or object_type in UNJUDGED_TYPES:
        return None
    return SPECIAL_LIMITS.get(object_type, STANDARD_LIMITS)
