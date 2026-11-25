from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class SupportType(StrEnum):
    """How a raised footpath is held up: thin poles or solid box supports."""

    POLE = "pole"
    BOX = "box"


class FootpathDetails(BaseModel):
    """Facts about a footpath, a path surface or path railings."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["footpath"]
    is_queue: bool
    editor_only: bool
    support_type: SupportType | None


class TerrainSurfaceDetails(BaseModel):
    """Facts about a terrain surface; ``preview_entry`` is the image set drawn on a flat single tile."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["terrain_surface"]
    smooths: bool
    preview_entry: int


class TerrainEdgeDetails(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: Literal["terrain_edge"]
    has_doors: bool


class WaterDetails(BaseModel):
    """The colors a water object gives to moving water, as red, green and blue values."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["water"]
    colors: tuple[tuple[int, int, int], ...]


type ObjectDetails = Annotated[
    FootpathDetails | TerrainSurfaceDetails | TerrainEdgeDetails | WaterDetails, Field(discriminator="kind")
]
