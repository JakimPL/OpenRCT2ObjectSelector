from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest

pytest_plugins = (
    "tests.fixtures.installation",
    "tests.fixtures.fonts",
    "tests.fixtures.slots",
    "tests.fixtures.rides",
    "tests.fixtures.views",
    "tests.fixtures.palettes",
)

from objectselector.custom_palettes.store import CustomPaletteStore
from objectselector.custom_themes.store import CustomThemeStore
from objectselector.export.injection import KeptPassive, NewRides, UnusedUndecided, UsedUndecided
from objectselector.export.settings import ExportSettings
from objectselector.formats.dat.descriptor import LegacyDescriptor
from objectselector.formats.park.container import Chunk, ChunkId, ParkContainer
from objectselector.formats.park.objects_chunk import ObjectList, write_object_list
from objectselector.graphics.sprite import Sprite
from objectselector.library.store import LibraryStore
from objectselector.objects.reference import JsonReference, LegacyReference
from objectselector.objects.types import ObjectType

GAME_DIRECTORY = Path("D:/Games/RCT2")
PICTURE = Sprite(pixels=np.array([[0, 10, 0], [10, 20, 10]], dtype=np.uint8), x_offset=0, y_offset=0)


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


@pytest.fixture
def export_settings() -> ExportSettings:
    """Export settings that differ from the dialog's starting choices in every option."""
    return ExportSettings(
        park="landscape/Empty.park",
        name="Castle park",
        new_rides=NewRides.RESEARCH,
        unused_undecided=UnusedUndecided.REMOVE,
        used_undecided=UsedUndecided.PASSIVE,
        kept_passive=KeptPassive.BUILDABLE,
    )


@pytest.fixture
def library(tmp_path: Path) -> Iterator[LibraryStore]:
    """An empty record of objects taken out of the library."""
    store = LibraryStore(tmp_path / "data" / "library.sqlite")
    yield store
    store.close()


@pytest.fixture
def custom_themes(tmp_path: Path) -> Iterator[CustomThemeStore]:
    """An empty store of the themes the user made."""
    store = CustomThemeStore(tmp_path / "data" / "custom_themes.sqlite")
    yield store
    store.close()


@pytest.fixture
def custom_palettes(tmp_path: Path) -> Iterator[CustomPaletteStore]:
    """An empty store of the palettes the user made."""
    store = CustomPaletteStore(tmp_path / "data" / "custom_palettes.sqlite")
    yield store
    store.close()


class FixedPictures:
    """Gives every object file the same small picture, in place of decoding images from the catalog."""

    def picture(self, path: str) -> Sprite | None:
        return PICTURE


@pytest.fixture
def pictures() -> FixedPictures:
    return FixedPictures()
