from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from objectselector.objects.types import ObjectType


class RemovalScope(StrEnum):
    """What one removal takes away: one object, its whole color set, or a theme together with its custom objects."""

    OBJECT = "object"
    COLOR_SET = "color_set"
    THEME_AND_OBJECTS = "theme_and_objects"


class RemovedFile(BaseModel):
    """A file moved out of the object folder; ``identity`` is the park key it carried, to recognize it if it returns."""

    model_config = ConfigDict(frozen=True)

    path: str
    quarantined: str
    identity: str | None


class Removal(BaseModel):
    """One object taken out of the library, with every file that held it."""

    model_config = ConfigDict(frozen=True)

    key: str
    name: str
    object_type: ObjectType
    removed_at: datetime
    files: tuple[RemovedFile, ...]
