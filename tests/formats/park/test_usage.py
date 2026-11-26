import pytest

from objectselector.errors import ParkFormatError
from objectselector.formats.park.banners import read_banner_objects
from objectselector.formats.park.container import Chunk, ChunkId, ParkContainer
from objectselector.formats.park.objects_chunk import ObjectList, write_object_list
from objectselector.formats.park.research import Research, ResearchItem, read_research, write_research
from objectselector.formats.park.restricted import read_restricted, write_restricted
from objectselector.formats.park.rides import RideUsage, read_ride_usage
from objectselector.formats.park.tiles import read_tile_usage
from objectselector.formats.park.usage import read_park_usage
from objectselector.objects.reference import JsonReference
from objectselector.objects.types import ObjectType
from tests.fixtures.parks import NO_SLOT, banner, banners_chunk, element, ride, rides_chunk, tiles_chunk, word

SURFACE, PATH, SMALL, ENTRANCE, WALL, LARGE, BANNER = 0, 1, 3, 4, 5, 6, 7
VERSION = 63


def json(object_type: ObjectType, name: str) -> JsonReference:
    return JsonReference(object_type=object_type, identifier=f"a.{object_type.value}.{name}", version="1.0")


TILES = tiles_chunk(
    [
        element(SURFACE, {9: 3, 10: 1}),
        element(PATH, {**word(5, 300), **word(7, 2), 9: 5}),
        element(PATH, {**word(5, 7), 11: 0x20}),
        element(SMALL, word(5, 1000)),
        element(SMALL, word(5, NO_SLOT)),
        element(WALL, word(5, 4)),
        element(LARGE, word(5, 9)),
        element(ENTRANCE, {5: 2, **word(8, 6), **word(13, 1)}),
        element(ENTRANCE, {5: 0, **word(8, 99), **word(13, 77)}),
        element(BANNER, word(5, 12)),
    ]
)


def test_tiles_name_the_objects_each_kind_of_element_uses() -> None:
    usage = read_tile_usage(TILES)
    assert usage.slots == {
        ObjectType.TERRAIN_SURFACE: {3},
        ObjectType.TERRAIN_EDGE: {1},
        ObjectType.FOOTPATH: {7},
        ObjectType.FOOTPATH_SURFACE: {300, 6},
        ObjectType.FOOTPATH_RAILINGS: {2},
        ObjectType.PATH_ADDITION: {4},
        ObjectType.SMALL_SCENERY: {1000},
        ObjectType.WALL: {4},
        ObjectType.LARGE_SCENERY: {9},
        ObjectType.PARK_ENTRANCE: {1},
    }
    assert usage.banners == {12}


def test_cut_short_map_is_reported_as_damage() -> None:
    with pytest.raises(ParkFormatError):
        read_tile_usage(TILES[:-5])


def test_banners_map_their_number_to_their_object() -> None:
    data = banners_chunk([banner(12, 3, "Welcome"), banner(40, 0, "")])
    assert read_banner_objects(data) == {12: 3, 40: 0}


def test_rides_give_their_ride_station_and_music_objects() -> None:
    rides = [
        ride(0, ride_slot=5, station_slot=2, music_slot=7, name="Twister", measured_moments=3),
        ride(1, ride_slot=9, station_slot=2, music_slot=NO_SLOT, name="", measured_moments=0),
    ]
    assert read_ride_usage(rides_chunk(rides), VERSION) == RideUsage(
        rides=frozenset({5, 9}), stations=frozenset({2}), music=frozenset({7})
    )


def test_ride_list_that_does_not_add_up_gives_no_answer() -> None:
    data = rides_chunk([ride(0, ride_slot=5, station_slot=2, music_slot=7, name="A", measured_moments=0)])
    assert read_ride_usage(data + b"\x00", VERSION) is None
    assert read_ride_usage(data[:-3], VERSION) is None
    assert read_ride_usage(data, 40) is None


def test_restricted_list_round_trips() -> None:
    entries = ((ObjectType.SMALL_SCENERY, 4), (ObjectType.WALL, 1))
    assert read_restricted(write_restricted(entries)) == entries
    assert read_restricted(write_restricted(())) == ()


def test_research_round_trips_with_and_without_current_items() -> None:
    coaster = ResearchItem(kind=1, base_ride_type=52, slot=3, flags=0, category=2)
    theme = ResearchItem(kind=0, base_ride_type=0, slot=1, flags=0, category=6)
    busy = Research(
        status=(2, 63, 1, 400, 3, 14), last_item=coaster, next_item=theme, uninvented=(theme,), invented=(coaster,)
    )
    idle = Research(status=(0, 0, 0, 0, 255, 255), last_item=None, next_item=None, uninvented=(), invented=())
    assert read_research(write_research(busy)) == busy
    assert read_research(write_research(idle)) == idle


def park(*chunks: Chunk) -> ParkContainer:
    objects = ObjectList(
        lists={
            ObjectType.RIDE: (json(ObjectType.RIDE, "a"), None, json(ObjectType.RIDE, "c")),
            ObjectType.STATION: (json(ObjectType.STATION, "plain"),),
            ObjectType.MUSIC: (json(ObjectType.MUSIC, "rock"),),
        }
    )
    return ParkContainer(VERSION, 57, (Chunk(ChunkId.OBJECTS, write_object_list(objects)), *chunks))


def test_park_usage_joins_map_banners_rides_and_the_restricted_list() -> None:
    rides = rides_chunk([ride(0, ride_slot=2, station_slot=0, music_slot=NO_SLOT, name="A", measured_moments=0)])
    usage = read_park_usage(
        park(
            Chunk(ChunkId.TILES, TILES),
            Chunk(ChunkId.BANNERS, banners_chunk([banner(12, 3, "Hi")])),
            Chunk(ChunkId.RIDES, rides),
            Chunk(ChunkId.RESTRICTED_OBJECTS, write_restricted(((ObjectType.WALL, 4),))),
        )
    )
    assert usage.rides_exact
    assert usage.uses(ObjectType.BANNER, 3) and usage.uses(ObjectType.RIDE, 2) and usage.uses(ObjectType.STATION, 0)
    assert not usage.uses(ObjectType.RIDE, 0) and not usage.uses(ObjectType.MUSIC, 0)
    assert usage.is_passive(ObjectType.WALL, 4) and not usage.is_passive(ObjectType.WALL, 5)


def test_unreadable_ride_list_counts_every_loaded_ride_object_as_used() -> None:
    usage = read_park_usage(park(Chunk(ChunkId.RIDES, b"\x01\x00\x00\x00\x00\x00\x00\x00\x07")))
    assert not usage.rides_exact
    assert usage.in_use[ObjectType.RIDE] == {0, 2}
    assert usage.in_use[ObjectType.STATION] == {0} and usage.in_use[ObjectType.MUSIC] == {0}


def test_park_without_map_or_rides_uses_nothing() -> None:
    usage = read_park_usage(park())
    assert usage.rides_exact and not usage.passive
    assert not any(usage.in_use.values())
