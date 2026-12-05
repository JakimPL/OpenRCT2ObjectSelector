from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from objectselector.graphics.water_palettes import WaterPalettes
from objectselector.objects.rides import RideCategory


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
    """The palettes a water object gives the game, which set the colors of the whole park."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["water"]
    palettes: WaterPalettes


class TileOffset(BaseModel):
    """Where one tile of a large scenery object sits from the object's origin, in the game's map units."""

    model_config = ConfigDict(frozen=True)

    x: int
    y: int
    z: int


class LargeSceneryDetails(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: Literal["large_scenery"]
    tiles: tuple[TileOffset, ...]


class CarSprites(BaseModel):
    """Where a car's flat-track images sit in the ride's image table."""

    model_config = ConfigDict(frozen=True)

    first_image: int
    rotation_frames: int
    frames_per_rotation: int


class RideDetails(BaseModel):
    """Facts about a ride, shop or stall.

    ``ride_types`` holds the game's identifiers such as ``wooden_rc``. ``expected_images`` is the size the image
    table needs for the cars the object declares.
    """

    model_config = ConfigDict(frozen=True)

    kind: Literal["ride"]
    ride_types: tuple[str, ...]
    category: RideCategory | None
    minimum_cars: int
    maximum_cars: int
    seats: int
    sells: tuple[str, ...]
    cars: tuple[CarSprites, ...]
    expected_images: int


type ObjectDetails = Annotated[
    FootpathDetails | TerrainSurfaceDetails | TerrainEdgeDetails | WaterDetails | RideDetails | LargeSceneryDetails,
    Field(discriminator="kind"),
]
