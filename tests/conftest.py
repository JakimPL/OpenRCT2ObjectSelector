from pathlib import Path

import pytest

pytest_plugins = ("tests.fixtures.installation", "tests.fixtures.fonts", "tests.fixtures.slots", "tests.fixtures.rides")

from objectselector.formats.dat.descriptor import LegacyDescriptor
from objectselector.formats.park.container import Chunk, ChunkId, ParkContainer
from objectselector.formats.park.objects_chunk import ObjectList, write_object_list
from objectselector.objects.reference import JsonReference, LegacyReference
from objectselector.objects.types import ObjectType

GAME_DIRECTORY = Path("D:/Games/RCT2")


@pytest.fixture
def game_directory() -> Path:
    return GAME_DIRECTORY


@pytest.fixture
def user_directory(tmp_path: Path) -> Path:
    directory = tmp_path / "OpenRCT2"
    directory.mkdir()
    (directory / "config.ini").write_text(
        f'[general]\nautosave = 1\ngame_path = "{GAME_DIRECTORY.as_posix()}"\n', encoding="utf-8"
    )
    return directory


@pytest.fixture
def object_list() -> ObjectList:
    return ObjectList(
        lists={
            ObjectType.RIDE: (LegacyReference(descriptor=LegacyDescriptor(flags=0x40, name="#RCT1TOI", checksum=0)),),
            ObjectType.SMALL_SCENERY: (),
            ObjectType.WATER: (LegacyReference(descriptor=LegacyDescriptor(flags=0x09, name="WTRCYAN ", checksum=5)),),
            ObjectType.FOOTPATH_SURFACE: (
                JsonReference(
                    object_type=ObjectType.FOOTPATH_SURFACE, identifier="rct1.footpath_surface.tarmac", version="1.0.0"
                ),
                None,
            ),
        }
    )


@pytest.fixture
def container(object_list: ObjectList) -> ParkContainer:
    return ParkContainer(
        target_version=63,
        minimum_version=57,
        chunks=(
            Chunk(ChunkId.AUTHORING, b"author" * 50),
            Chunk(ChunkId.OBJECTS, write_object_list(object_list)),
            Chunk(ChunkId.TILES, bytes(4000)),
        ),
    )
