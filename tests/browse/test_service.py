from collections.abc import Iterator
from pathlib import Path

import pytest

from objectselector.browse.changes import Change, ChangeKind
from objectselector.browse.combining import Operation
from objectselector.browse.service import EditorService
from objectselector.browse.view import CatalogView
from objectselector.decisions.model import Decision, RestoreOutcome, Reversal
from objectselector.decisions.store import DecisionStore
from objectselector.errors import UnknownObjectError, UnknownSelectionError
from objectselector.paths import OpenRCT2Layout
from tests.browse.conftest import RecordingListener

CASTLE = "json:a.scenery_group.castle"
RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"
ME = "editor-one"
OTHER = "editor-two"


@pytest.fixture
def service(view: CatalogView, listener: RecordingListener, tmp_path: Path) -> Iterator[EditorService]:
    decisions = DecisionStore(tmp_path / "selections.sqlite")
    openrct2 = OpenRCT2Layout(user_directory=tmp_path / "user", install_directory=tmp_path / "install")
    yield EditorService(view, decisions, openrct2, listener)
    decisions.close()


@pytest.fixture
def selection(service: EditorService, listener: RecordingListener) -> int:
    created = service.create("Park", origin=ME).identifier
    listener.changes.clear()
    return created


class TestChangeScenario:
    """Each saved edit is reported once, naming the editor page that made it."""

    def test_selection_changes_are_reported(self, service: EditorService, listener: RecordingListener) -> None:
        park = service.create("Park", origin=ME).identifier
        service.rename(park, "Fantasy", origin=OTHER)
        copy = service.duplicate(park, "Copy", origin=ME).identifier
        service.delete(park, origin=OTHER)
        assert listener.changes == [
            Change(kind=ChangeKind.SELECTIONS, selection=park, keys=(), origin=ME),
            Change(kind=ChangeKind.SELECTIONS, selection=park, keys=(), origin=OTHER),
            Change(kind=ChangeKind.SELECTIONS, selection=copy, keys=(), origin=ME),
            Change(kind=ChangeKind.SELECTIONS, selection=park, keys=(), origin=OTHER),
        ]
        with pytest.raises(UnknownSelectionError):
            service.state(park)

    def test_decisions_are_reported_with_their_keys(
        self, service: EditorService, listener: RecordingListener, selection: int
    ) -> None:
        service.decide_objects(selection, {RED: Decision.KEEP, BLUE: Decision.KEEP}, origin=ME)
        service.decide_theme(selection, CASTLE, Decision.REJECT, origin=OTHER)
        assert listener.changes == [
            Change(kind=ChangeKind.OBJECTS, selection=selection, keys=(RED, BLUE), origin=ME),
            Change(kind=ChangeKind.THEMES, selection=selection, keys=(CASTLE,), origin=OTHER),
        ]

    def test_failed_writes_are_not_reported(
        self, service: EditorService, listener: RecordingListener, selection: int
    ) -> None:
        with pytest.raises(UnknownObjectError):
            service.decide_objects(selection, {"json:missing": Decision.KEEP}, origin=ME)
        with pytest.raises(UnknownSelectionError):
            service.decide_theme(selection + 1, CASTLE, Decision.KEEP, origin=ME)
        assert listener.changes == []

    def test_combined_selections_are_reported(
        self, service: EditorService, listener: RecordingListener, selection: int
    ) -> None:
        combination = service.combination(selection, selection, Operation.UNION)
        created = service.create_combined(name="Both", combination=combination, origin=OTHER)
        assert listener.changes == [
            Change(kind=ChangeKind.SELECTIONS, selection=created.identifier, keys=(), origin=OTHER)
        ]


class TestUndoScenario:
    """An undo keeps what another person changed since, and reports only what it put back."""

    def test_undo_restores_only_unchanged_objects(
        self, service: EditorService, listener: RecordingListener, selection: int
    ) -> None:
        previous = service.decide_objects(selection, {RED: Decision.KEEP, TOWER: Decision.KEEP}, origin=ME)
        service.decide_objects(selection, {TOWER: Decision.REJECT}, origin=OTHER)
        listener.changes.clear()
        reversals = {key: Reversal(restore=decision, expected=Decision.KEEP) for key, decision in previous.items()}
        outcome = service.restore_objects(selection, reversals, origin=ME)
        assert outcome == RestoreOutcome(restored=(RED,), skipped=(TOWER,))
        assert listener.changes == [Change(kind=ChangeKind.OBJECTS, selection=selection, keys=(RED,), origin=ME)]
        assert service.state(selection).own == {TOWER: Decision.REJECT}

    def test_undo_that_restores_nothing_is_silent(
        self, service: EditorService, listener: RecordingListener, selection: int
    ) -> None:
        service.decide_theme(selection, CASTLE, Decision.KEEP, origin=ME)
        service.decide_theme(selection, CASTLE, Decision.REJECT, origin=OTHER)
        listener.changes.clear()
        outcome = service.restore_theme(selection, CASTLE, Reversal(restore=None, expected=Decision.KEEP), origin=ME)
        assert outcome == RestoreOutcome(restored=(), skipped=(CASTLE,))
        assert listener.changes == []
