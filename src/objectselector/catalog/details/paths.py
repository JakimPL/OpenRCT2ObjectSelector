from typing import Final

from pydantic import JsonValue

from objectselector.catalog.details.model import FootpathDetails, SupportType
from objectselector.formats.dat.reader import LegacyObject

LEGACY_SUPPORT_TYPE_OFFSET: Final = 0x0A
LEGACY_FLAGS_OFFSET: Final = 0x0B
LEGACY_EDITOR_ONLY: Final = 1 << 2
LEGACY_POLE_SUPPORT: Final = 1
POLE_SUPPORT: Final = "pole"


def legacy_footpath(legacy: LegacyObject) -> FootpathDetails:
    """A legacy footpath holds a path, its queue and its railings, so it counts as a plain path with supports."""
    header = legacy.header.raw
    is_pole = header[LEGACY_SUPPORT_TYPE_OFFSET] == LEGACY_POLE_SUPPORT
    return FootpathDetails(
        kind="footpath",
        is_queue=False,
        editor_only=bool(header[LEGACY_FLAGS_OFFSET] & LEGACY_EDITOR_ONLY),
        support_type=SupportType.POLE if is_pole else SupportType.BOX,
    )


def json_surface(properties: dict[str, JsonValue]) -> FootpathDetails:
    return FootpathDetails(
        kind="footpath",
        is_queue=properties.get("isQueue") is True,
        editor_only=properties.get("editorOnly") is True,
        support_type=None,
    )


def json_railings(properties: dict[str, JsonValue]) -> FootpathDetails:
    """Reads the support type the way OpenRCT2 does: ``pole`` means poles, any other value box supports."""
    is_pole = properties.get("supportType") == POLE_SUPPORT
    return FootpathDetails(
        kind="footpath",
        is_queue=False,
        editor_only=False,
        support_type=SupportType.POLE if is_pole else SupportType.BOX,
    )
