import pytest

from objectselector.browse.changes import Change, ChangeKind
from objectselector.browse.combining import Operation
from objectselector.browse.service import EditorService
from objectselector.browse.view import CatalogView
from objectselector.catalog.record import SourceKind
from objectselector.decisions.model import Decision, RestoreOutcome, Reversal
from objectselector.errors import NotRemovableError, UnknownObjectError, UnknownSelectionError
from objectselector.library.model import RemovalScope
from tests.browse.conftest import EDITOR as ME
from tests.browse.conftest import RecordingListener

CASTLE = "json:a.scenery_group.castle"
RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"
OTHER = "editor-two"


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


@pytest.fixture
def built_in_tower(view: CatalogView) -> CatalogView:
    """The shared view, with the tower shipped with OpenRCT2 instead of added by the user."""
    path = view.objects[TOWER].path
    view.records[path] = view.records[path].model_copy(update={"source": SourceKind.BUILT_IN})
    return view


class TestRemovalPlanScenario:
    """A removal takes what the card shows, and never an object shipped with OpenRCT2."""

    def test_each_scope_takes_what_its_card_shows(self, service: EditorService) -> None:
        assert service.removal_plan(BLUE, RemovalScope.OBJECT) == [BLUE]
        assert service.removal_plan(BLUE, RemovalScope.COLOR_SET) == [RED, BLUE]
        assert service.removal_plan(CASTLE, RemovalScope.OBJECT) == [CASTLE]
        assert service.removal_plan(CASTLE, RemovalScope.THEME_AND_OBJECTS) == [CASTLE, RED, BLUE, TOWER]

    def test_built_in_objects_stay(self, service: EditorService, built_in_tower: CatalogView) -> None:
        assert not built_in_tower.removable(TOWER)
        assert service.removal_plan(CASTLE, RemovalScope.THEME_AND_OBJECTS) == [CASTLE, RED, BLUE]
        with pytest.raises(NotRemovableError):
            service.removal_plan(TOWER, RemovalScope.OBJECT)

    def test_unknown_objects_and_themes_are_refused(self, service: EditorService) -> None:
        with pytest.raises(UnknownObjectError):
            service.removal_plan("json:missing", RemovalScope.OBJECT)
        with pytest.raises(UnknownObjectError):
            service.removal_plan(RED, RemovalScope.THEME_AND_OBJECTS)
