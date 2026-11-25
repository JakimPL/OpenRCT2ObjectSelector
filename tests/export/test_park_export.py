from pathlib import Path

import pytest

from objectselector.errors import DestinationExistsError, ObjectLimitError
from objectselector.export.limits import OBJECT_LIMITS
from objectselector.export.park_export import export_park, merge_selection
from objectselector.formats.dat.descriptor import LegacyDescriptor
from objectselector.formats.park.container import ChunkId, ParkContainer, read_park, write_park
from objectselector.formats.park.objects_chunk import ObjectList, read_object_list
from objectselector.objects.reference import JsonReference, LegacyReference
from objectselector.objects.types import ObjectType

BENCH = JsonReference(object_type=ObjectType.SMALL_SCENERY, identifier="a.scenery_small.bench", version="1.0.0")
TREE = LegacyReference(descriptor=LegacyDescriptor(flags=0x01, name="TREE1   ", checksum=3))
NEW_WATER = LegacyReference(descriptor=LegacyDescriptor(flags=0x09, name="WTRGREEN", checksum=7))
SCENARIO_TEXT = JsonReference(object_type=ObjectType.SCENARIO_META, identifier="a.scenario_meta.x", version="1.0.0")


def test_merge_appends_new_objects_after_template_slots(object_list: ObjectList) -> None:
    merged, report = merge_selection(object_list, [BENCH, TREE, BENCH])
    assert merged.lists[ObjectType.SMALL_SCENERY] == (BENCH, TREE)
    assert merged.lists[ObjectType.FOOTPATH_SURFACE] == object_list.lists[ObjectType.FOOTPATH_SURFACE]
    assert report.added == {ObjectType.SMALL_SCENERY: 2}
    assert report.already_present == 1


def test_merge_replaces_single_object_types(object_list: ObjectList) -> None:
    merged, _ = merge_selection(object_list, [NEW_WATER])
    assert merged.lists[ObjectType.WATER] == (NEW_WATER,)


def test_merge_counts_objects_the_template_has(object_list: ObjectList) -> None:
    existing = object_list.lists[ObjectType.RIDE][0]
    assert existing is not None
    _, report = merge_selection(object_list, [existing, SCENARIO_TEXT])
    assert report.already_present == 1
    assert report.skipped == 1
    assert report.added_total == 0


def test_merge_rejects_too_many_objects(object_list: ObjectList) -> None:
    banners = [
        JsonReference(object_type=ObjectType.BANNER, identifier=f"a.footpath_banner.b{index}", version="1.0.0")
        for index in range(OBJECT_LIMITS[ObjectType.BANNER] + 1)
    ]
    with pytest.raises(ObjectLimitError):
        merge_selection(object_list, banners)


def test_export_writes_a_park_with_the_selection(tmp_path: Path, container: ParkContainer) -> None:
    template = tmp_path / "Empty.park"
    template.write_bytes(write_park(container))
    destination = tmp_path / "out" / "Selection.park"
    report = export_park(template=template, destination=destination, selection=[BENCH], overwrite=False)
    written = read_park(destination.read_bytes())
    assert read_object_list(written.chunk(ChunkId.OBJECTS)).references(ObjectType.SMALL_SCENERY) == (BENCH,)
    assert written.chunk(ChunkId.TILES) == container.chunk(ChunkId.TILES)
    assert report.added_total == 1


def test_export_keeps_existing_files_unless_asked(tmp_path: Path, container: ParkContainer) -> None:
    template = tmp_path / "Empty.park"
    template.write_bytes(write_park(container))
    with pytest.raises(DestinationExistsError):
        export_park(template=template, destination=template, selection=[BENCH], overwrite=False)
    export_park(template=template, destination=template, selection=[BENCH], overwrite=True)
