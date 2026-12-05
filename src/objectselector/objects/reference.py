from typing import Annotated, Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from objectselector.formats.dat.descriptor import LegacyDescriptor
from objectselector.objects.types import ObjectType

VERSION_FIELDS: Final = 3
EMPTY_VERSION: Final = "0.0.0"
JSON_KEY_PREFIX: Final = "json:"


class LegacyReference(BaseModel):
    """Points at a DAT object the way OpenRCT2 does: by its full 16-byte descriptor."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["legacy"] = "legacy"
    descriptor: LegacyDescriptor

    @property
    def object_type(self) -> ObjectType:
        return self.descriptor.object_type

    @property
    def key(self) -> str:
        return f"dat:{self.descriptor.flags:08X}|{self.descriptor.name}|{self.descriptor.checksum:08X}"


class JsonReference(BaseModel):
    """Points at a JSON object by its identifier; OpenRCT2 looks these up by identifier alone."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["json"] = "json"
    object_type: ObjectType
    identifier: str
    version: str

    @property
    def key(self) -> str:
        return f"{JSON_KEY_PREFIX}{self.identifier}"


type ObjectReference = Annotated[LegacyReference | JsonReference, Field(discriminator="kind")]


def normalize_version(version: str | None) -> str:
    """Formats a manifest version as ``X.Y.Z``, the form OpenRCT2 writes into park files."""
    if not version:
        return EMPTY_VERSION
    fields = [field for field in version.split(".") if field][:VERSION_FIELDS]
    numbers = [str(int(field)) if field.isdigit() else "0" for field in fields]
    return ".".join(numbers + ["0"] * (VERSION_FIELDS - len(numbers)))
