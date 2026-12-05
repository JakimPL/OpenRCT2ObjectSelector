from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from objectselector.catalog.details.model import ObjectDetails
from objectselector.objects.reference import ObjectReference
from objectselector.objects.types import ObjectType


class SourceKind(StrEnum):
    """Where an object file lives: the user's object folder, or the objects shipped with OpenRCT2."""

    CUSTOM = "custom"
    BUILT_IN = "built_in"


class FileFormat(StrEnum):
    DAT = "dat"
    PARKOBJ = "parkobj"
    JSON = "json"


class LoadStatus(StrEnum):
    """Whether the selector could read the file the way OpenRCT2 would."""

    OK = "ok"
    BROKEN = "broken"
    UNSUPPORTED = "unsupported"


class ObjectTraits(BaseModel):
    """Facts about an object's behavior that matter for previews and comparisons."""

    model_config = ConfigDict(frozen=True)

    has_primary_colour: bool
    has_secondary_colour: bool
    has_tertiary_colour: bool
    is_rotatable: bool
    height: int | None
    tile_count: int | None


NO_TRAITS = ObjectTraits(
    has_primary_colour=False,
    has_secondary_colour=False,
    has_tertiary_colour=False,
    is_rotatable=False,
    height=None,
    tile_count=None,
)


class ViewRole(StrEnum):
    """What a stored picture of an object shows."""

    PREVIEW = "preview"
    ROTATION = "rotation"
    ICON = "icon"
    PATH = "path"
    QUEUE = "queue"
    RAILINGS = "railings"
    CAR = "car"


class ObjectView(BaseModel):
    """Describes one stored picture: its role and its position among pictures with the same role."""

    model_config = ConfigDict(frozen=True)

    role: ViewRole
    number: int


class PartKind(StrEnum):
    """A piece of a footpath that can also exist as an object of its own."""

    PATH = "path"
    QUEUE = "queue"
    RAILINGS = "railings"


class ObjectPart(BaseModel):
    """An exact fingerprint of one piece of an object, for finding other objects that contain the same piece."""

    model_config = ConfigDict(frozen=True)

    kind: PartKind
    digest: str


class FileStamp(BaseModel):
    """Size and modification time, used to skip unchanged files when indexing again."""

    model_config = ConfigDict(frozen=True)

    path: str
    size: int
    modified: float


class ExportedTheme(BaseModel):
    """Marks a scenery group the selector exported for a theme made in it.

    ``token`` matches the stored theme; ``icon`` names the member shown on the tab, as the group's entries do.
    """

    model_config = ConfigDict(frozen=True)

    token: str
    icon: str | None


class ObjectRecord(BaseModel):
    """Everything the catalog knows about one object file."""

    model_config = ConfigDict(frozen=True)

    stamp: FileStamp
    source: SourceKind
    file_format: FileFormat
    status: LoadStatus
    problem: str | None
    object_type: ObjectType | None
    reference: ObjectReference | None
    name: str | None
    authors: tuple[str, ...]
    scenery_group: str | None
    group_members: tuple[str, ...]
    exported_theme: ExportedTheme | None
    legacy_identifier: str | None
    image_count: int
    traits: ObjectTraits
    details: ObjectDetails | None
    views: tuple[ObjectView, ...]
    parts: tuple[ObjectPart, ...]

    @property
    def path(self) -> str:
        return self.stamp.path


def bare_record(stamp: FileStamp, source: SourceKind, file_format: FileFormat) -> ObjectRecord:
    """A readable record that knows nothing about the object yet, for records that fill in only a few facts."""
    return ObjectRecord(
        stamp=stamp,
        source=source,
        file_format=file_format,
        status=LoadStatus.OK,
        problem=None,
        object_type=None,
        reference=None,
        name=None,
        authors=(),
        scenery_group=None,
        group_members=(),
        exported_theme=None,
        legacy_identifier=None,
        image_count=0,
        traits=NO_TRAITS,
        details=None,
        views=(),
        parts=(),
    )
