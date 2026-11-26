from pathlib import Path

import pytest

from objectselector.export.injection import (
    InjectionOptions,
    KeptPassive,
    NewRides,
    UnusedUndecided,
    UsedUndecided,
    Wanted,
    Wish,
)
from objectselector.export.park_export import InjectionRequest, inject
from objectselector.export.park_state import identify_by_reference, read_park_state
from objectselector.formats.park.container import ChunkId, read_park, write_park
from objectselector.formats.park.objects_chunk import read_object_list, write_object_list
from objectselector.formats.park.research import read_research, write_research
from objectselector.formats.park.restricted import read_restricted, write_restricted
from objectselector.formats.park.usage import read_park_usage
from objectselector.paths import DEFAULT_INSTALL_DIRECTORY, DEFAULT_USER_DIRECTORY, OpenRCT2Layout

pytestmark = pytest.mark.integration

GENTLE = InjectionOptions(
    new_rides=NewRides.AVAILABLE,
    unused_undecided=UnusedUndecided.KEEP,
    used_undecided=UsedUndecided.LEAVE,
    kept_passive=KeptPassive.LEAVE,
)
HARSH = InjectionOptions(
    new_rides=NewRides.RESEARCH,
    unused_undecided=UnusedUndecided.REMOVE,
    used_undecided=UsedUndecided.PASSIVE,
    kept_passive=KeptPassive.BUILDABLE,
)
EDITED_CHUNKS = {ChunkId.OBJECTS, ChunkId.RESTRICTED_OBJECTS, ChunkId.RESEARCH}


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


def real_parks() -> list[Path]:
    layout = OpenRCT2Layout(user_directory=DEFAULT_USER_DIRECTORY, install_directory=DEFAULT_INSTALL_DIRECTORY)
    folders = (layout.landscape_directory, layout.scenario_directory, layout.save_directory)
    return [path for folder in folders if folder.is_dir() for path in sorted(folder.glob("*.park"))]


def test_every_real_park_tells_what_it_uses() -> None:
    parks = real_parks()
    if not parks:
        pytest.skip("No parks on this computer")
    for path in parks:
        container = read_park(path.read_bytes())
        usage = read_park_usage(container)
        assert usage.rides_exact, path.name
        research = container.find(ChunkId.RESEARCH)
        restricted = container.find(ChunkId.RESTRICTED_OBJECTS)
        assert research is None or write_research(read_research(research)) == research, path.name
        assert restricted is None or write_restricted(read_restricted(restricted)) == restricted, path.name


def test_keeping_everything_a_real_park_loads_changes_no_chunk() -> None:
    parks = real_parks()
    if not parks:
        pytest.skip("No parks on this computer")
    for path in parks:
        container = read_park(path.read_bytes())
        state = read_park_state(container, identify_by_reference).state
        everything = Wanted(wishes={item.identity: Wish.KEEP for item in state.slots}, additions=())
        assert (
            inject(container, InjectionRequest(everything, GENTLE, identify_by_reference)).park == container
        ), path.name


def test_rejecting_everything_leaves_every_used_slot_of_a_real_park_alone() -> None:
    parks = real_parks()
    if not parks:
        pytest.skip("No parks on this computer")
    for path in parks:
        container = read_park(path.read_bytes())
        state = read_park_state(container, identify_by_reference).state
        nothing = Wanted(wishes={item.identity: Wish.REJECT for item in state.slots}, additions=())
        result = inject(container, InjectionRequest(nothing, HARSH, identify_by_reference)).park
        before = state.object_list.lists
        after = read_object_list(result.chunk(ChunkId.OBJECTS)).lists
        for item in state.slots:
            if item.in_use:
                assert after[item.object_type][item.slot] == before[item.object_type][item.slot], path.name
        for chunk in container.chunks:
            if chunk.identifier not in EDITED_CHUNKS:
                assert result.chunk(ChunkId(chunk.identifier)) == chunk.data, path.name
