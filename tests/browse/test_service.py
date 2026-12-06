import re

import pytest

from objectselector.browse.changes import Change, ChangeKind
from objectselector.browse.combining import Operation
from objectselector.browse.service import EditorService
from objectselector.browse.view import CatalogView
from objectselector.catalog.record import SourceKind
from objectselector.decisions.model import Decision, RestoreOutcome, Reversal, State
from objectselector.errors import NotRemovableError, UnknownObjectError, UnknownSelectionError
from objectselector.library.model import RemovalScope
from tests.browse.conftest import EDITOR as ME
from tests.browse.conftest import RecordingListener
from tests.fixtures.palettes import BLUE_WATER, GREEN_WATER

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
            service.snapshot(park)

    def test_decisions_are_reported_with_their_keys(
        self, service: EditorService, listener: RecordingListener, selection: int
    ) -> None:
        service.decide_objects(selection, {RED: Decision.KEEP, BLUE: Decision.KEEP}, origin=ME)
        service.decide_themes(selection, {CASTLE: Decision.REJECT}, origin=OTHER)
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
            service.decide_themes(selection + 1, {CASTLE: Decision.KEEP}, origin=ME)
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
        assert service.snapshot(selection).state.own == {TOWER: Decision.REJECT}

    def test_undo_that_restores_nothing_is_silent(
        self, service: EditorService, listener: RecordingListener, selection: int
    ) -> None:
        service.decide_themes(selection, {CASTLE: Decision.KEEP}, origin=ME)
        service.decide_themes(selection, {CASTLE: Decision.REJECT}, origin=OTHER)
        listener.changes.clear()
        reversal = Reversal(restore=None, expected=Decision.KEEP)
        outcome = service.restore_themes(selection, {CASTLE: reversal}, origin=ME)
        assert outcome == RestoreOutcome(restored=(), skipped=(CASTLE,))
        assert listener.changes == []


@pytest.fixture
def built_in_tower(view: CatalogView) -> CatalogView:
    """The shared view, with the tower shipped with OpenRCT2 instead of added by the user."""
    path = view.objects[TOWER].path
    view.records[path] = view.records[path].model_copy(update={"source": SourceKind.BUILT_IN})
    return view


def planned(service: EditorService, keys: list[str], scope: RemovalScope) -> list[str]:
    return [entry.key for entry in service.removal_plan(keys, scope).entries]


class TestRemovalPlanScenario:
    """A removal takes what the cards show, each object once, and never an object shipped with OpenRCT2."""

    def test_each_scope_takes_what_its_card_shows(self, service: EditorService) -> None:
        assert planned(service, [BLUE], RemovalScope.OBJECT) == [BLUE]
        assert planned(service, [BLUE], RemovalScope.COLOR_SET) == [RED, BLUE]
        assert planned(service, [CASTLE], RemovalScope.OBJECT) == [CASTLE]
        assert planned(service, [CASTLE], RemovalScope.THEME_AND_OBJECTS) == [CASTLE, RED, BLUE, TOWER]

    def test_several_cards_take_each_object_once(self, service: EditorService) -> None:
        assert planned(service, [TOWER, BLUE], RemovalScope.OBJECT) == [TOWER, BLUE]
        assert planned(service, [RED, BLUE], RemovalScope.COLOR_SET) == [RED, BLUE]

    def test_built_in_objects_stay_and_are_counted(self, service: EditorService, built_in_tower: CatalogView) -> None:
        assert not built_in_tower.removable(TOWER)
        plan = service.removal_plan([CASTLE], RemovalScope.THEME_AND_OBJECTS)
        assert ([entry.key for entry in plan.entries], plan.staying) == ([CASTLE, RED, BLUE], 1)
        assert service.removal_plan([TOWER, BLUE], RemovalScope.OBJECT).staying == 1

    @pytest.mark.usefixtures("built_in_tower")
    def test_nothing_removable_is_refused_by_name(self, service: EditorService) -> None:
        with pytest.raises(NotRemovableError, match=re.escape(service.view.objects[TOWER].name)):
            service.removal_plan([TOWER], RemovalScope.OBJECT)
        with pytest.raises(NotRemovableError, match="All 2 objects"):
            service.removal_plan([TOWER, TOWER], RemovalScope.OBJECT)

    def test_unknown_objects_and_themes_are_refused(self, service: EditorService) -> None:
        with pytest.raises(UnknownObjectError):
            service.removal_plan(["json:missing"], RemovalScope.OBJECT)
        with pytest.raises(UnknownObjectError):
            service.removal_plan([BLUE, "json:missing"], RemovalScope.OBJECT)
        with pytest.raises(UnknownObjectError):
            service.removal_plan([RED], RemovalScope.THEME_AND_OBJECTS)


@pytest.mark.usefixtures("files_stay")
class TestSnapshotScenario:
    """A request reads the view and the state from one snapshot, even while objects leave the library."""

    def test_a_snapshot_keeps_its_view_through_a_removal(self, service: EditorService, selection: int) -> None:
        before = service.snapshot(selection)
        service.remove_from_library([TOWER], RemovalScope.OBJECT, origin=ME)
        after = service.snapshot(selection)
        assert TOWER in before.view.objects and TOWER in before.state.objects
        assert TOWER not in after.view.objects and TOWER not in after.state.objects
        for snapshot in (before, after):
            assert set(snapshot.state.objects) == set(snapshot.view.objects)

    def test_a_removed_object_is_unknown_to_later_snapshots(self, service: EditorService, selection: int) -> None:
        service.remove_from_library([CASTLE], RemovalScope.OBJECT, origin=ME)
        snapshot = service.snapshot(selection)
        assert snapshot.view.object(TOWER).key == TOWER
        with pytest.raises(UnknownObjectError):
            snapshot.view.theme(CASTLE)
        with pytest.raises(UnknownObjectError):
            snapshot.view.object(CASTLE)
        with pytest.raises(UnknownObjectError):
            service.remove_from_library([CASTLE], RemovalScope.OBJECT, origin=ME)

    def test_combining_reads_one_view(self, service: EditorService, selection: int) -> None:
        service.decide_objects(selection, {TOWER: Decision.KEEP}, origin=ME)
        service.remove_from_library([TOWER], RemovalScope.OBJECT, origin=ME)
        combination = service.combination(selection, selection, Operation.UNION)
        preview = service.combination_snapshot(combination)
        assert set(preview.state.objects) == set(preview.view.objects)


class TestOneWaterScenario:
    """Keeps palettes one after another, then undoes the switch."""

    def test_keeping_a_palette_switches_the_park_to_it(self, palette_service: EditorService, selection: int) -> None:
        palette_service.decide_objects(selection, {BLUE_WATER: Decision.KEEP}, origin=ME)
        previous = palette_service.decide_objects(selection, {GREEN_WATER: Decision.KEEP}, origin=ME)
        assert previous == {GREEN_WATER: None, BLUE_WATER: Decision.KEEP}
        state = palette_service.snapshot(selection).state
        assert state.objects[GREEN_WATER].state == State.KEEP
        assert state.objects[BLUE_WATER].state == State.UNDECIDED

    def test_one_undo_restores_the_previous_palette(self, palette_service: EditorService, selection: int) -> None:
        palette_service.decide_objects(selection, {BLUE_WATER: Decision.KEEP}, origin=ME)
        previous = palette_service.decide_objects(selection, {GREEN_WATER: Decision.KEEP}, origin=ME)
        current = palette_service.decisions.object_decisions(selection)
        reversals = {key: Reversal(restore=was, expected=current.get(key)) for key, was in previous.items()}
        palette_service.restore_objects(selection, reversals, origin=ME)
        assert palette_service.decisions.object_decisions(selection) == {BLUE_WATER: Decision.KEEP}

    def test_the_switch_is_announced_for_both(
        self, palette_service: EditorService, selection: int, listener: RecordingListener
    ) -> None:
        palette_service.decide_objects(selection, {BLUE_WATER: Decision.KEEP}, origin=ME)
        listener.changes.clear()
        palette_service.decide_objects(selection, {GREEN_WATER: Decision.KEEP}, origin=ME)
        assert listener.changes[0].keys == (GREEN_WATER, BLUE_WATER)
