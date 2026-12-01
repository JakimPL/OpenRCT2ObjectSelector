from objectselector.catalog.record import ObjectRecord
from objectselector.objects.types import ObjectType
from objectselector.similarity.grouping import ObjectGroups
from objectselector.themes.membership import theme_members
from tests.fixtures.records import json_record, legacy_record

SCENERY_GROUP_CODE = 0x07
SMALL_SCENERY_CODE = 0x01


def groups_for(records: dict[str, ObjectRecord], duplicates: dict[str, str]) -> dict[str, ObjectGroups]:
    return {
        path: ObjectGroups(duplicate=duplicates.get(path, path), variant=duplicates.get(path, path), family=None)
        for path in records
    }


def test_groups_hold_the_objects_they_list() -> None:
    items = [
        legacy_record(
            "GROUP.DAT", "SCGTREES", object_type_code=SCENERY_GROUP_CODE, members=("TREE1", "a.b.bench", "GONE")
        ),
        legacy_record("TREE1.DAT", "TREE1", object_type_code=SMALL_SCENERY_CODE),
        legacy_record("copy/TREE1.DAT", "TREE1", object_type_code=SMALL_SCENERY_CODE),
        json_record("bench.parkobj", "a.b.bench", ObjectType.SMALL_SCENERY),
        legacy_record("ROCK.DAT", "ROCK", object_type_code=SMALL_SCENERY_CODE).model_copy(
            update={"scenery_group": "SCGTREES"}
        ),
        legacy_record("EMPTY.DAT", "SCGEMPTY", object_type_code=SCENERY_GROUP_CODE),
    ]
    records = {item.path: item for item in items}
    members = theme_members(records, groups_for(records, {"copy/TREE1.DAT": "TREE1.DAT"}))
    assert members == {"GROUP.DAT": {"TREE1.DAT", "bench.parkobj"}, "EMPTY.DAT": set()}


def test_json_groups_list_dat_objects_in_dat_form() -> None:
    group = json_record("group.parkobj", "a.scenery_group.mixed", ObjectType.SCENERY_GROUP).model_copy(
        update={"group_members": ("$DAT:00000001|TREE1   ", "$DAT:00000001|BENCH   ", "a.b.bench")}
    )
    items = [
        group,
        legacy_record("TREE1.DAT", "TREE1", object_type_code=SMALL_SCENERY_CODE),
        json_record("bench.parkobj", "a.b.bench", ObjectType.SMALL_SCENERY),
    ]
    records = {item.path: item for item in items}
    members = theme_members(records, groups_for(records, {}))
    assert members == {"group.parkobj": {"TREE1.DAT", "bench.parkobj"}}
