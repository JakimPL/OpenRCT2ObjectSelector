from pydantic import JsonValue

from objectselector.catalog.details.model import LargeSceneryDetails, TileOffset
from objectselector.formats.dat.reader import LegacyObject


def legacy_large_scenery(legacy: LegacyObject) -> LargeSceneryDetails:
    return LargeSceneryDetails(
        kind="large_scenery", tiles=tuple(TileOffset(x=tile.x, y=tile.y, z=tile.z) for tile in legacy.tiles)
    )


def coordinate(tile: dict[str, JsonValue], axis: str) -> int:
    value = tile.get(axis)
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def json_large_scenery(properties: dict[str, JsonValue]) -> LargeSceneryDetails:
    listed = properties.get("tiles")
    tiles = [tile for tile in listed if isinstance(tile, dict)] if isinstance(listed, list) else []
    return LargeSceneryDetails(
        kind="large_scenery",
        tiles=tuple(
            TileOffset(x=coordinate(tile, "x"), y=coordinate(tile, "y"), z=coordinate(tile, "z")) for tile in tiles
        ),
    )
