from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from objectselector.errors import ImageReferenceError

G1_PREFIX: Final = "$G1"
CSG_PREFIX: Final = "$CSG"
LEGACY_OBJECT_PREFIX: Final = "$RCT2:OBJDATA/"
ARCHIVE_PREFIX: Final = "$LGX:"
RANGE_OPEN: Final = "["
RANGE_CLOSE: Final = "]"
RANGE_SEPARATOR: Final = ".."


class ReferenceKind(StrEnum):
    EMPTY = "empty"
    G1 = "g1"
    CSG = "csg"
    LEGACY_OBJECT = "legacy_object"
    ARCHIVE = "archive"
    FILE = "file"


@dataclass(frozen=True)
class ImageReference:
    """A string image entry from ``object.json``, split into where the images come from and which ones."""

    kind: ReferenceKind
    source: str
    indices: tuple[int, ...] | None


def parse_range(text: str) -> tuple[int, ...]:
    """Parses ``[n]`` or ``[a..b]``; a descending range selects no images, matching OpenRCT2's loader."""
    inner = text[1:-1]
    parts = inner.split(RANGE_SEPARATOR)
    if len(parts) == 1:
        return (int(parts[0]),)
    left, right = int(parts[0]), int(parts[1])
    return tuple(range(left, right + 1))


def split_source_and_range(text: str) -> tuple[str, tuple[int, ...] | None]:
    start = text.find(RANGE_OPEN)
    end = text.find(RANGE_CLOSE)
    if start < 0 or end < start:
        return text, None
    try:
        return text[:start], parse_range(text[start : end + 1])
    except ValueError as error:
        raise ImageReferenceError(text) from error


def parse_reference(text: str) -> ImageReference:
    if not text:
        return ImageReference(kind=ReferenceKind.EMPTY, source="", indices=())
    for prefix, kind in (
        (LEGACY_OBJECT_PREFIX, ReferenceKind.LEGACY_OBJECT),
        (ARCHIVE_PREFIX, ReferenceKind.ARCHIVE),
        (CSG_PREFIX, ReferenceKind.CSG),
        (G1_PREFIX, ReferenceKind.G1),
    ):
        if text.startswith(prefix):
            source, indices = split_source_and_range(text[len(prefix) :])
            if indices is None and kind in (ReferenceKind.G1, ReferenceKind.CSG, ReferenceKind.LEGACY_OBJECT):
                raise ImageReferenceError(text)
            return ImageReference(kind=kind, source=source, indices=indices)
    return ImageReference(kind=ReferenceKind.FILE, source=text, indices=None)
