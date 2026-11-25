import random
from pathlib import Path

import pytest

from objectselector.errors import ObjectFormatError
from objectselector.formats.dat.reader import read_legacy_file
from objectselector.formats.parkobj.reader import read_park_object_file
from objectselector.formats.parkobj.sources import ImageSourceLibrary
from objectselector.paths import (
    DEFAULT_CACHE_DIRECTORY,
    DEFAULT_DATA_DIRECTORY,
    DEFAULT_INSTALL_DIRECTORY,
    DEFAULT_USER_DIRECTORY,
)
from objectselector.settings.model import Settings, discover_settings

SAMPLE_SIZE = 200
SEED = 0
MAXIMUM_FAILURE_SHARE = 0.1

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def settings() -> Settings:
    if not (DEFAULT_USER_DIRECTORY / "config.ini").is_file():
        pytest.skip("OpenRCT2 is not set up on this computer")
    return discover_settings(
        user_directory=DEFAULT_USER_DIRECTORY,
        install_directory=DEFAULT_INSTALL_DIRECTORY,
        cache_directory=DEFAULT_CACHE_DIRECTORY,
        data_directory=DEFAULT_DATA_DIRECTORY,
    )


def sample(paths: list[Path]) -> list[Path]:
    return random.Random(SEED).sample(paths, min(SAMPLE_SIZE, len(paths)))


def test_most_legacy_objects_decode(settings: Settings) -> None:
    files = sample([path for path in settings.openrct2.object_directory.rglob("*") if path.suffix.lower() == ".dat"])
    failures = 0
    for path in files:
        try:
            legacy = read_legacy_file(path)
            for index in range(min(4, len(legacy.images))):
                legacy.images.sprite(index)
        except ObjectFormatError:
            failures += 1
    assert failures <= MAXIMUM_FAILURE_SHARE * len(files)


def test_park_objects_decode(settings: Settings) -> None:
    library = ImageSourceLibrary(
        g1_file=settings.rct2.graphics_file,
        csg_files=settings.rct1.csg_files if settings.rct1 is not None else None,
        legacy_object_directory=settings.rct2.object_data_directory,
    )
    files = sample(list(settings.openrct2.object_directory.rglob("*.parkobj")))
    for path in files:
        park_object = read_park_object_file(path, library)
        for slot in park_object.images[:4]:
            slot.load()
