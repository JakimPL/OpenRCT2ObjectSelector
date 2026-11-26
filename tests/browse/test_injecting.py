import pytest

from objectselector.browse.injecting import wanted
from objectselector.browse.states import compute_state
from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.catalog.record import ObjectPart, ObjectRecord, PartKind, SourceKind
from objectselector.decisions.model import Decision
from objectselector.export.injection import (
    InjectionOptions,
    KeptPassive,
    NewRides,
    Outcome,
    ParkState,
    UnusedUndecided,
    UsedUndecided,
    plan_injection,
)
from objectselector.formats.park.objects_chunk import ObjectList
from objectselector.objects.types import ObjectType
from tests.fixtures.records import json_record, legacy_record
from tests.fixtures.views import CLEAN

TIME_TWISTER_PATH = 0x25
CUSTOM_PATH = 0x05
EMPTY_PARK = ParkState(slots=(), object_list=ObjectList(lists={}), restricted=(), research=None)
OPTIONS = InjectionOptions(
    new_rides=NewRides.AVAILABLE,
    unused_undecided=UnusedUndecided.KEEP,
    used_undecided=UsedUndecided.LEAVE,
    kept_passive=KeptPassive.LEAVE,
)


def with_parts(record: ObjectRecord, *parts: tuple[PartKind, str], source: SourceKind) -> ObjectRecord:
    pieces = tuple(ObjectPart(kind=kind, digest=digest) for kind, digest in parts)
    return record.model_copy(update={"parts": pieces, "source": source})


def entry(record: ObjectRecord) -> ObjectEntry:
    assert record.reference is not None
    key = record.reference.key
    return ObjectEntry(
        key=key, record=record, reference=record.reference, files=[record.path], quality=CLEAN, set_key=key
    )


@pytest.fixture
def paths() -> CatalogView:
    """An original Time Twister footpath, a custom path drawn with the same surface, and OpenRCT2's own pieces."""
    records = [
        with_parts(
            legacy_record("FUTRPATH.DAT", "FUTRPATH", object_type_code=TIME_TWISTER_PATH),
            (PartKind.PATH, "circuit"),
            (PartKind.QUEUE, "circuit queue"),
            (PartKind.RAILINGS, "circuit railings"),
            source=SourceKind.CUSTOM,
        ),
        with_parts(
            legacy_record("MYPATH.DAT", "MYPATH", object_type_code=CUSTOM_PATH),
            (PartKind.PATH, "circuit"),
            source=SourceKind.CUSTOM,
        ),
        with_parts(
            json_record("surface.parkobj", "rct2tt.footpath_surface.circuitboard", ObjectType.FOOTPATH_SURFACE),
            (PartKind.PATH, "circuit"),
            source=SourceKind.BUILT_IN,
        ),
        with_parts(
            json_record("queue.parkobj", "rct2tt.footpath_surface.queue_circuitboard", ObjectType.FOOTPATH_SURFACE),
            (PartKind.QUEUE, "circuit queue"),
            source=SourceKind.BUILT_IN,
        ),
        with_parts(
            json_record("railings.parkobj", "rct2tt.footpath_railings.circuitboard", ObjectType.FOOTPATH_RAILINGS),
            (PartKind.RAILINGS, "circuit railings"),
            source=SourceKind.BUILT_IN,
        ),
    ]
    objects = {item.key: item for item in map(entry, records)}
    return CatalogView(
        objects=objects,
        sets={key: [key] for key in objects},
        themes={},
        files={},
        broken=[],
        records={record.path: record for record in records},
        neighbors_of={},
    )


def key_of(view: CatalogView, path: str) -> str:
    reference = view.records[path].reference
    assert reference is not None
    return reference.key


def kept(view: CatalogView, own: dict[str, Decision]) -> list[str]:
    return [addition.identity for addition in wanted(view, compute_state(view, own, {})).additions]


class TestOldPathScenario:
    """A kept footpath of the original games brings along the OpenRCT2 pieces a park opens it with."""

    def test_an_original_path_brings_its_openrct2_pieces(self, paths: CatalogView) -> None:
        original = key_of(paths, "FUTRPATH.DAT")
        assert kept(paths, {original: Decision.KEEP}) == [
            original,
            key_of(paths, "surface.parkobj"),
            key_of(paths, "queue.parkobj"),
            key_of(paths, "railings.parkobj"),
        ]

    def test_a_rejected_piece_stays_out(self, paths: CatalogView) -> None:
        original, queue = key_of(paths, "FUTRPATH.DAT"), key_of(paths, "queue.parkobj")
        additions = kept(paths, {original: Decision.KEEP, queue: Decision.REJECT})
        assert queue not in additions and len(additions) == 3

    def test_a_custom_path_goes_in_as_it_is(self, paths: CatalogView) -> None:
        custom = key_of(paths, "MYPATH.DAT")
        assert kept(paths, {custom: Decision.KEEP}) == [custom]

    def test_the_park_gets_the_pieces_and_not_the_original(self, paths: CatalogView) -> None:
        original = key_of(paths, "FUTRPATH.DAT")
        selection = wanted(paths, compute_state(paths, {original: Decision.KEEP}, {}))
        plan = plan_injection(EMPTY_PARK, selection, OPTIONS)
        assert plan.report.of(Outcome.OLD_PATH) == [paths.objects[original].name]
        assert plan.report.of(Outcome.ADDED) == [
            "rct2tt.footpath_surface.circuitboard",
            "rct2tt.footpath_surface.queue_circuitboard",
            "rct2tt.footpath_railings.circuitboard",
        ]
        assert ObjectType.FOOTPATH not in plan.object_list.lists
