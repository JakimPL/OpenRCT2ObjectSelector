from collections.abc import Iterator
from pathlib import Path

import pytest

from objectselector.browse.changes import Change
from objectselector.browse.service import EditorService
from objectselector.browse.view import CatalogView, ObjectEntry, ThemeEntry
from objectselector.decisions.store import DecisionStore
from objectselector.objects.types import ObjectType
from objectselector.paths import OpenRCT2Layout
from objectselector.quality.report import IssueCode, QualityReport
from tests.fixtures.records import json_record, legacy_record

CLEAN = QualityReport(issues=(), metrics=None)
EDITOR = "editor-one"


class RecordingListener:
    """Keeps every change it hears about, in order."""

    def __init__(self) -> None:
        self.changes: list[Change] = []

    def changed(self, change: Change) -> None:
        self.changes.append(change)


@pytest.fixture
def listener() -> RecordingListener:
    return RecordingListener()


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
        files={},
        broken=[broken],
        neighbors_of={red.key: [tower.key]},
        records={item.path: item.record for item in objects.values()}
        | {"copy/blue.parkobj": json_record("copy/blue.parkobj", "a.scenery_wall.blue", ObjectType.WALL)},
    )


@pytest.fixture
def service(view: CatalogView, listener: RecordingListener, tmp_path: Path) -> Iterator[EditorService]:
    """The editor over ``view``, with an empty selections file and OpenRCT2 folders holding no parks."""
    decisions = DecisionStore(tmp_path / "selections.sqlite")
    openrct2 = OpenRCT2Layout(user_directory=tmp_path / "user", install_directory=tmp_path / "install")
    yield EditorService(view, decisions, openrct2, listener)
    decisions.close()


@pytest.fixture
def selection(service: EditorService, listener: RecordingListener) -> int:
    """An empty selection made by editor page ``EDITOR``; the listener starts out having heard nothing."""
    created = service.create("Park", origin=EDITOR).identifier
    listener.changes.clear()
    return created
