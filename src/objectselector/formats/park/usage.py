from dataclasses import dataclass
from typing import Final

from objectselector.formats.park.banners import read_banner_objects
from objectselector.formats.park.container import ChunkId, ParkContainer
from objectselector.formats.park.objects_chunk import ObjectList, read_object_list
from objectselector.formats.park.restricted import RestrictedSlot, read_restricted
from objectselector.formats.park.rides import RideUsage, read_ride_usage
from objectselector.formats.park.tiles import TileUsage, read_tile_usage
from objectselector.objects.types import ObjectType

ALWAYS_USED_TYPES: Final = frozenset(
    {ObjectType.WATER, ObjectType.CLIMATE, ObjectType.PEEP_NAMES, ObjectType.PEEP_ANIMATIONS}
)
NO_TILES = TileUsage(slots={}, banners=frozenset())
NO_RIDES = RideUsage(rides=frozenset(), stations=frozenset(), music=frozenset())


@dataclass(frozen=True)
class ParkUsage:
    """Which object slots a park depends on.

    ``in_use`` holds the slots something on the map or a ride refers to. ``passive`` holds the scenery slots the
    park keeps out of the building menus. ``rides_exact`` tells whether the ride list was read completely; when it
    was not, every loaded ride, station style and music object counts as in use.
    """

    in_use: dict[ObjectType, frozenset[int]]
    passive: frozenset[RestrictedSlot]
    rides_exact: bool

    def uses(self, object_type: ObjectType, slot: int) -> bool:
        """Whether the park depends on a slot; water, climate, guest names and animations always count."""
        return object_type in ALWAYS_USED_TYPES or slot in self.in_use.get(object_type, frozenset())

    def is_passive(self, object_type: ObjectType, slot: int) -> bool:
        return (object_type, slot) in self.passive


def loaded_slots(objects: ObjectList, object_type: ObjectType) -> frozenset[int]:
    slots = objects.lists.get(object_type, ())
    return frozenset(index for index, slot in enumerate(slots) if slot is not None)


def ride_slots(container: ParkContainer, objects: ObjectList) -> tuple[RideUsage, bool]:
    """Reads the rides' objects, falling back to "every loaded one" when the ride list cannot be read fully."""
    data = container.find(ChunkId.RIDES)
    if data is None:
        return NO_RIDES, True
    usage = read_ride_usage(data, container.target_version)
    if usage is not None:
        return usage, True
    everything = RideUsage(
        rides=loaded_slots(objects, ObjectType.RIDE),
        stations=loaded_slots(objects, ObjectType.STATION),
        music=loaded_slots(objects, ObjectType.MUSIC),
    )
    return everything, False


def banner_slots(container: ParkContainer, tiles: TileUsage) -> frozenset[int]:
    data = container.find(ChunkId.BANNERS)
    banner_objects = read_banner_objects(data) if data is not None else {}
    return frozenset(banner_objects[number] for number in tiles.banners if number in banner_objects)


def read_park_usage(container: ParkContainer) -> ParkUsage:
    """Works out what a park uses from its map, banners, rides and restricted list."""
    objects = read_object_list(container.chunk(ChunkId.OBJECTS))
    tile_data = container.find(ChunkId.TILES)
    tiles = read_tile_usage(tile_data) if tile_data is not None else NO_TILES
    rides, exact = ride_slots(container, objects)
    restricted = container.find(ChunkId.RESTRICTED_OBJECTS)
    in_use = {
        **tiles.slots,
        ObjectType.BANNER: banner_slots(container, tiles),
        ObjectType.RIDE: rides.rides,
        ObjectType.STATION: rides.stations,
        ObjectType.MUSIC: rides.music,
    }
    return ParkUsage(
        in_use=in_use,
        passive=frozenset(read_restricted(restricted)) if restricted is not None else frozenset(),
        rides_exact=exact,
    )
