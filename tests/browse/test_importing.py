from dataclasses import dataclass

import pytest

from objectselector.browse.importing import MissingMembers, import_park
from objectselector.browse.states import compute_state
from objectselector.browse.view import CatalogView
from objectselector.decisions.model import Decision, State
from objectselector.formats.dat.descriptor import LegacyDescriptor
from objectselector.formats.park.container import Chunk, ChunkId, ParkContainer, write_park
from objectselector.formats.park.objects_chunk import ObjectList, write_object_list
from objectselector.objects.reference import JsonReference, LegacyReference
from objectselector.objects.types import ObjectType

CASTLE = "json:a.scenery_group.castle"
RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"
RIDE = "json:a.ride.coaster"


def json_slot(object_type: ObjectType, identifier: str) -> JsonReference:
    return JsonReference(object_type=object_type, identifier=identifier, version="1.0.0")


@pytest.fixture
def park() -> bytes:
    """A park with the castle theme, only its red wall, the coaster, and an object the catalog lacks."""
    object_list = ObjectList(
        lists={
            ObjectType.SCENERY_GROUP: (json_slot(ObjectType.SCENERY_GROUP, "a.scenery_group.castle"),),
            ObjectType.WALL: (json_slot(ObjectType.WALL, "a.scenery_wall.red"), None),
            ObjectType.RIDE: (
                json_slot(ObjectType.RIDE, "a.ride.coaster"),
                LegacyReference(descriptor=LegacyDescriptor(flags=0, name="UNKNOWN ", checksum=1)),
            ),
        }
    )
    container = ParkContainer(
        target_version=63, minimum_version=57, chunks=(Chunk(ChunkId.OBJECTS, write_object_list(object_list)),)
    )
    return write_park(container)


@dataclass(frozen=True)
class MissingCase:
    missing: MissingMembers
    member_decision: Decision | None
    member_state: State


@pytest.mark.parametrize(
    "case",
    [
        MissingCase(missing=MissingMembers.REJECT, member_decision=Decision.REJECT, member_state=State.REJECT),
        MissingCase(missing=MissingMembers.THEME, member_decision=None, member_state=State.KEEP),
        MissingCase(missing=MissingMembers.UNDECIDED, member_decision=Decision.UNDECIDED, member_state=State.UNDECIDED),
    ],
)
def test_import_keeps_themes_and_handles_missing_members(view: CatalogView, park: bytes, case: MissingCase) -> None:
    imported = import_park(view, park, case.missing)
    assert imported.themes == {CASTLE: Decision.KEEP}
    assert imported.objects.get(RIDE) == Decision.KEEP
    assert RED not in imported.objects
    assert imported.objects.get(BLUE) == case.member_decision
    assert imported.objects.get(TOWER) == case.member_decision
    state = compute_state(view, imported.objects, imported.themes)
    assert state.objects[RED].state == State.KEEP
    assert state.objects[BLUE].state == case.member_state
    report = imported.report
    assert (report.kept_themes, report.kept_objects, report.inherited_objects, report.missing_members) == (1, 1, 1, 2)
    assert report.unknown == ["UNKNOWN"]


def test_resolve_matches_copies_and_dat_names(view: CatalogView) -> None:
    view.records["red.parkobj"] = view.records["red.parkobj"].model_copy(update={"legacy_identifier": "WALLRED"})
    descriptor = LegacyDescriptor(flags=0x03, name="WALLRED ", checksum=9)
    assert view.resolve(LegacyReference(descriptor=descriptor), ObjectType.WALL) == RED
    assert view.resolve(json_slot(ObjectType.WALL, "a.scenery_wall.blue"), ObjectType.WALL) == BLUE
    assert view.resolve(json_slot(ObjectType.WALL, "a.scenery_wall.gone"), ObjectType.WALL) is None
