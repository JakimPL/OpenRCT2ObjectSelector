from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector.catalog.thumbnails import PREVIEW_TABLE
from objectselector.graphics.palette import IndexArray
from objectselector.graphics.render import apply_remap
from objectselector.graphics.sprite import Sprite, trimmed
from objectselector.objects.reference import JSON_KEY_PREFIX


class SampleGroup(StrEnum):
    """Where a sample picture sits in the palette preview."""

    LAND = "land"
    SCENERY = "scenery"
    RIDE = "ride"


class Sample(BaseModel):
    """An object whose picture shows how a palette looks in the park."""

    model_config = ConfigDict(frozen=True)

    identifier: str
    group: SampleGroup

    @property
    def key(self) -> str:
        return f"{JSON_KEY_PREFIX}{self.identifier}"


SAMPLES: Final = (
    *(
        Sample(identifier=f"rct2.terrain_surface.{name}", group=SampleGroup.LAND)
        for name in ("grass", "sand", "dirt", "rock", "martian")
    ),
    Sample(identifier="rct2.terrain_edge.rock", group=SampleGroup.LAND),
    *(Sample(identifier=f"rct2.scenery_small.{name}", group=SampleGroup.SCENERY) for name in ("tcf", "tap", "tbc")),
    Sample(identifier="rct2.footpath_surface.tarmac", group=SampleGroup.SCENERY),
    Sample(identifier="rct2.ride.wmouse", group=SampleGroup.RIDE),
    Sample(identifier="rct2.ride.balln", group=SampleGroup.RIDE),
)


def sample_pixels(picture: Sprite) -> IndexArray:
    """The picture's palette indices with remappable areas in the preview colors, trimmed to what it shows.

    The result paints correctly with any palette, since every index left points into the palette itself.
    """
    return trimmed(apply_remap(picture, PREVIEW_TABLE).pixels)
