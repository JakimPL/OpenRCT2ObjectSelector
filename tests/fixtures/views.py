import pytest

from objectselector.browse.view import CatalogView, Exported, ObjectEntry, ThemeEntry
from objectselector.catalog.record import ExportedTheme
from objectselector.custom_themes.linking import with_custom_themes
from objectselector.custom_themes.model import CustomTheme
from objectselector.objects.types import ObjectType
from objectselector.quality.report import IssueCode, QualityReport
from tests.fixtures.records import json_record, legacy_record

CLEAN = QualityReport(issues=(), metrics=None)
VILLAGE_TOKEN = "0123456789abcdef0123456789abcdef"
SHARED_TOKEN = "fedcba9876543210fedcba9876543210"


def entry(path: str, identifier: str, object_type: ObjectType, *, set_key: str, themes: list[str]) -> ObjectEntry:
    record = json_record(path, identifier, object_type)
    assert record.reference is not None
    return ObjectEntry(
        key=record.reference.key,
        record=record,
        reference=record.reference,
        files=[path],
        quality=CLEAN,
        set_key=f"json:{set_key}",
        themes=themes,
    )


@pytest.fixture
def view() -> CatalogView:
    """Two themes: a ``castle`` theme holding walls and a tower, a ``garden`` theme sharing the tower.

    ``red``/``blue`` are colors of one wall set; ``ride`` belongs to no theme.
    """
    castle = entry(
        "castle.parkobj",
        "a.scenery_group.castle",
        ObjectType.SCENERY_GROUP,
        set_key="a.scenery_group.castle",
        themes=[],
    )
    garden = entry(
        "garden.parkobj",
        "a.scenery_group.garden",
        ObjectType.SCENERY_GROUP,
        set_key="a.scenery_group.garden",
        themes=[],
    )
    red = entry("red.parkobj", "a.scenery_wall.red", ObjectType.WALL, set_key="a.scenery_wall.red", themes=[castle.key])
    blue = entry(
        "blue.parkobj", "a.scenery_wall.blue", ObjectType.WALL, set_key="a.scenery_wall.red", themes=[castle.key]
    )
    tower = entry(
        "tower.parkobj",
        "a.scenery_small.tower",
        ObjectType.SMALL_SCENERY,
        set_key="a.scenery_small.tower",
        themes=[castle.key, garden.key],
    )
    ride = entry("ride.parkobj", "a.ride.coaster", ObjectType.RIDE, set_key="a.ride.coaster", themes=[])
    blue.files.append("copy/blue.parkobj")
    tower.quality = QualityReport(issues=(IssueCode.TINY,), metrics=None)
    objects = {item.key: item for item in (castle, garden, red, blue, tower, ride)}
    broken = legacy_record("BROKEN.DAT", "BROKEN", object_type_code=1)
    return CatalogView(
        objects=objects,
        sets={
            castle.key: [castle.key],
            garden.key: [garden.key],
            red.key: [red.key, blue.key],
            tower.key: [tower.key],
            ride.key: [ride.key],
        },
        themes={
            castle.key: ThemeEntry(key=castle.key, object=castle, members=[red.key, blue.key, tower.key]),
            garden.key: ThemeEntry(key=garden.key, object=garden, members=[tower.key]),
        },
        exported=Exported(themes={}, palettes={}),
        broken=[broken],
        neighbors_of={red.key: [tower.key]},
        records={item.path: item.record for item in objects.values()}
        | {"copy/blue.parkobj": json_record("copy/blue.parkobj", "a.scenery_wall.blue", ObjectType.WALL)},
    )


@pytest.fixture
def village() -> CustomTheme:
    """A theme of yours holding the tower and the red wall, plus an object the catalog doesn't have."""
    return CustomTheme(
        token=VILLAGE_TOKEN,
        name="Village",
        icon=None,
        members=("json:a.scenery_small.tower", "json:gone.scenery_small.hut", "json:a.scenery_wall.red"),
    )


@pytest.fixture
def village_view(view: CatalogView, village: CustomTheme) -> CatalogView:
    """``view`` with the ``village`` theme of yours linked in."""
    return with_custom_themes(view, [village])


@pytest.fixture
def shared_view(view: CatalogView) -> CatalogView:
    """``view`` with a scenery group the selector exported elsewhere, "Shared village", holding the tower and red.

    Its tab shows the red wall. No theme of yours matches it, so it is listed as a theme of its own.
    """
    group = entry(
        "objectselector/shared.parkobj",
        f"objectselector.scenery_group.{SHARED_TOKEN}",
        ObjectType.SCENERY_GROUP,
        set_key=f"objectselector.scenery_group.{SHARED_TOKEN}",
        themes=[],
    )
    exported = ExportedTheme(token=SHARED_TOKEN, icon="a.scenery_wall.red")
    group.record = group.record.model_copy(update={"exported_theme": exported, "name": "Shared village"})
    members = ["json:a.scenery_small.tower", "json:a.scenery_wall.red"]
    view.objects[group.key] = group
    view.sets[group.key] = [group.key]
    view.records[group.path] = group.record
    view.exported.themes[group.key] = ThemeEntry(key=group.key, object=group, members=members)
    return with_custom_themes(view, [])
