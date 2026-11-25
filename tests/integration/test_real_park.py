import pytest

from objectselector.formats.park.container import ChunkId, read_park, write_park
from objectselector.formats.park.objects_chunk import read_object_list, write_object_list
from objectselector.paths import DEFAULT_INSTALL_DIRECTORY, DEFAULT_USER_DIRECTORY, OpenRCT2Layout

pytestmark = pytest.mark.integration


def test_template_landscape_round_trips() -> None:
    template = OpenRCT2Layout(
        user_directory=DEFAULT_USER_DIRECTORY, install_directory=DEFAULT_INSTALL_DIRECTORY
    ).default_template
    if not template.is_file():
        pytest.skip("No template landscape on this computer")
    container = read_park(template.read_bytes())
    objects = container.chunk(ChunkId.OBJECTS)
    assert write_object_list(read_object_list(objects)) == objects
    assert read_park(write_park(container)) == container
