from pathlib import Path

import pytest

from objectselector.errors import DestinationExistsError, ObjectLimitError
from objectselector.export.injection import (
    Addition,
    InjectionOptions,
    KeptPassive,
    NewRides,
    Outcome,
    UnusedUndecided,
    UsedUndecided,
    Wanted,
    Wish,
)
from objectselector.export.limits import OBJECT_LIMITS
from objectselector.export.park_export import InjectionRequest, export_park
from objectselector.export.park_state import identify_by_reference, read_park_state
from objectselector.formats.park.container import ChunkId, ParkContainer, read_park, write_park
from objectselector.formats.park.objects_chunk import read_object_list
from objectselector.objects.reference import JsonReference, ObjectReference
from objectselector.objects.types import ObjectType

BENCH = JsonReference(object_type=ObjectType.SMALL_SCENERY, identifier="a.scenery_small.bench", version="1.0.0")
OPTIONS = InjectionOptions(
    new_rides=NewRides.AVAILABLE,
    unused_undecided=UnusedUndecided.KEEP,
    used_undecided=UsedUndecided.LEAVE,
    kept_passive=KeptPassive.LEAVE,
)


def keeping(*references: ObjectReference) -> InjectionRequest:
    additions = tuple(
        Addition(
            object_type=reference.object_type,
            identity=reference.key,
            name=reference.key,
            reference=reference,
            research=None,
        )
        for reference in references
    )
    wanted = Wanted(wishes={addition.identity: Wish.KEEP for addition in additions}, additions=additions)
    return InjectionRequest(wanted=wanted, options=OPTIONS, identify=identify_by_reference)


@pytest.fixture
def source(tmp_path: Path, container: ParkContainer) -> Path:
    path = tmp_path / "Empty.park"
    path.write_bytes(write_park(container))
    return path


def test_export_writes_a_park_with_the_selection(tmp_path: Path, source: Path, container: ParkContainer) -> None:
    destination = tmp_path / "out" / "Selection.park"
    injection = export_park(source=source, destination=destination, request=keeping(BENCH), overwrite=False)
    written = read_park(destination.read_bytes())
    assert read_object_list(written.chunk(ChunkId.OBJECTS)).references(ObjectType.SMALL_SCENERY) == (BENCH,)
    assert written.chunk(ChunkId.TILES) == container.chunk(ChunkId.TILES)
    assert injection.report.of(Outcome.ADDED) == [BENCH.key]
    assert injection.rides_exact


def test_export_keeps_existing_files_unless_asked(source: Path) -> None:
    with pytest.raises(DestinationExistsError):
        export_park(source=source, destination=source, request=keeping(BENCH), overwrite=False)
    export_park(source=source, destination=source, request=keeping(BENCH), overwrite=True)


def test_export_stops_when_kept_objects_find_no_room(tmp_path: Path, source: Path) -> None:
    banners = [
        JsonReference(object_type=ObjectType.BANNER, identifier=f"a.footpath_banner.b{index}", version="1.0.0")
        for index in range(OBJECT_LIMITS[ObjectType.BANNER] + 1)
    ]
    destination = tmp_path / "Full.park"
    with pytest.raises(ObjectLimitError):
        export_park(source=source, destination=destination, request=keeping(*banners), overwrite=False)
    assert not destination.exists()


def test_park_state_names_objects_and_marks_what_every_park_needs(container: ParkContainer) -> None:
    read = read_park_state(container, identify_by_reference)
    by_type = {item.object_type: item for item in read.state.slots}
    assert by_type[ObjectType.WATER].in_use
    assert not by_type[ObjectType.RIDE].in_use
    assert by_type[ObjectType.RIDE].name == "#RCT1TOI"
    assert by_type[ObjectType.FOOTPATH_SURFACE].identity == "json:rct1.footpath_surface.tarmac"
    assert read.state.research is None and read.state.restricted == ()
