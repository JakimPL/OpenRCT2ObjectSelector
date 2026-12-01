import json
from pathlib import Path

import numpy as np

from objectselector.browse.view import CatalogView, CustomThemeEntry
from objectselector.catalog.extraction import json_group_members
from objectselector.custom_themes.group_object import group_file, group_manifest
from objectselector.custom_themes.keys import custom_key, token_of_identifier
from objectselector.formats.parkobj.reader import read_park_object_file
from objectselector.formats.parkobj.sources import ImageSourceLibrary
from objectselector.graphics.sprite import Sprite
from objectselector.graphics.tab_icon import TAB_HEIGHT, TAB_WIDTH
from tests.fixtures.views import VILLAGE_TOKEN

PICTURE = Sprite(pixels=np.array([[0, 10], [10, 245]], dtype=np.uint8), x_offset=0, y_offset=0)


def village_entry(view: CatalogView) -> CustomThemeEntry:
    theme = view.theme(custom_key(VILLAGE_TOKEN))
    assert isinstance(theme, CustomThemeEntry)
    return theme


def test_the_manifest_lists_the_members_and_marks_the_theme(village_view: CatalogView) -> None:
    manifest = json.loads(group_manifest(village_entry(village_view), village_view).model_dump_json())
    assert token_of_identifier(manifest["id"]) == VILLAGE_TOKEN
    assert manifest["objectType"] == "scenery_group"
    assert manifest["properties"]["entries"] == ["a.scenery_small.tower", "a.scenery_wall.red"]
    assert manifest["strings"] == {"name": {"en-GB": "Village"}}
    assert manifest["objectSelector"] == {"format": 1, "theme": VILLAGE_TOKEN, "icon": "a.scenery_small.tower"}


def test_the_file_reads_back_as_a_scenery_group(village_view: CatalogView, tmp_path: Path) -> None:
    path = tmp_path / "village.parkobj"
    path.write_bytes(group_file(village_entry(village_view), village_view, PICTURE))
    library = ImageSourceLibrary(g1_file=tmp_path / "g1.dat", csg_files=None, legacy_object_directory=tmp_path)
    park_object = read_park_object_file(path, library)
    assert park_object.problems == ()
    assert park_object.manifest.name == "Village"
    assert json_group_members(park_object.manifest.properties) == ("a.scenery_small.tower", "a.scenery_wall.red")
    tabs = [slot.load() for slot in park_object.images]
    assert [(tab.width, tab.height) for tab in tabs] == [(TAB_WIDTH, TAB_HEIGHT)] * 2
    assert all(10 in tab.pixels for tab in tabs)
    assert not any(245 in tab.pixels[2:-1, 2:-2] for tab in tabs)


def test_renaming_keeps_the_identifier(village_view: CatalogView) -> None:
    theme = village_entry(village_view)
    renamed = CustomThemeEntry(
        key=theme.key,
        token=theme.token,
        name="Hamlet",
        members=theme.members,
        icon=theme.icon,
        icon_path=theme.icon_path,
    )
    assert group_manifest(renamed, village_view).identifier == group_manifest(theme, village_view).identifier
