from typing import Final

from pydantic import JsonValue

from objectselector.catalog.details.model import TerrainEdgeDetails, TerrainSurfaceDetails

PREVIEW_LENGTH: Final = 1
PREVIEW_ROTATION: Final = 0
PREVIEW_VARIATION: Final = 0
DEFAULT_ENTRY: Final = 0


def matches(entry: dict[str, JsonValue], key: str, wanted: int) -> bool:
    value = entry.get(key)
    return value is None or value == wanted


def preview_special(entry: JsonValue) -> int | None:
    """The image set of a special entry that applies to the flat, above-ground tile OpenRCT2 draws as a preview."""
    if not isinstance(entry, dict) or entry.get("underground") is True or entry.get("grid") is True:
        return None
    applies = (
        matches(entry, "length", PREVIEW_LENGTH)
        and matches(entry, "rotation", PREVIEW_ROTATION)
        and matches(entry, "variation", PREVIEW_VARIATION)
    )
    index = entry.get("index")
    return index if applies and isinstance(index, int) else None


def default_entry(properties: dict[str, JsonValue]) -> int:
    default = properties.get("default")
    normal = default.get("normal") if isinstance(default, dict) else None
    return normal if isinstance(normal, int) else DEFAULT_ENTRY


def preview_entry(properties: dict[str, JsonValue]) -> int:
    special = properties.get("special")
    candidates = [preview_special(entry) for entry in special] if isinstance(special, list) else []
    return next((index for index in candidates if index is not None), default_entry(properties))


def json_terrain_surface(properties: dict[str, JsonValue]) -> TerrainSurfaceDetails:
    return TerrainSurfaceDetails(
        kind="terrain_surface",
        smooths=properties.get("smoothWithSelf") is True or properties.get("smoothWithOther") is True,
        preview_entry=preview_entry(properties),
    )


def json_terrain_edge(properties: dict[str, JsonValue]) -> TerrainEdgeDetails:
    return TerrainEdgeDetails(kind="terrain_edge", has_doors=properties.get("hasDoors") is True)
