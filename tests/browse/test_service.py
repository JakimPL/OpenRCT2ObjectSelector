import pytest

from objectselector.browse.changes import ALL_SELECTIONS, Change, ChangeKind
from objectselector.browse.combining import Operation
from objectselector.browse.service import EditorService
from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.catalog.record import SourceKind
from objectselector.custom_themes.keys import custom_key
from objectselector.custom_themes.model import MembershipReversal
from objectselector.decisions.model import Decision, Origin, Resolution, RestoreOutcome, Reversal, State
from objectselector.errors import (
    IconNotMemberError,
    NotAdoptableError,
    NotRemovableError,
    NotThemeableError,
    UnknownCustomThemeError,
    UnknownObjectError,
    UnknownSelectionError,
)
from objectselector.library.model import Removal, RemovalScope
from tests.browse.conftest import EDITOR as ME
from tests.browse.conftest import RecordingListener
from tests.fixtures.views import SHARED_TOKEN

CASTLE = "json:a.scenery_group.castle"
RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"
RIDE = "json:a.ride.coaster"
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
        assert service.snapshot(selection).state.own == {TOWER: Decision.REJECT}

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


def planned(service: EditorService, key: str, scope: RemovalScope) -> list[str]:
    return [entry.key for entry in service.removal_plan(key, scope)]


class TestRemovalPlanScenario:
    """A removal takes what the card shows, and never an object shipped with OpenRCT2."""

    def test_each_scope_takes_what_its_card_shows(self, service: EditorService) -> None:
        assert planned(service, BLUE, RemovalScope.OBJECT) == [BLUE]
        assert planned(service, BLUE, RemovalScope.COLOR_SET) == [RED, BLUE]
        assert planned(service, CASTLE, RemovalScope.OBJECT) == [CASTLE]
        assert planned(service, CASTLE, RemovalScope.THEME_AND_OBJECTS) == [CASTLE, RED, BLUE, TOWER]

    def test_built_in_objects_stay(self, service: EditorService, built_in_tower: CatalogView) -> None:
        assert not built_in_tower.removable(TOWER)
        assert planned(service, CASTLE, RemovalScope.THEME_AND_OBJECTS) == [CASTLE, RED, BLUE]
        with pytest.raises(NotRemovableError):
            service.removal_plan(TOWER, RemovalScope.OBJECT)

    def test_unknown_objects_and_themes_are_refused(self, service: EditorService) -> None:
        with pytest.raises(UnknownObjectError):
            service.removal_plan("json:missing", RemovalScope.OBJECT)
        with pytest.raises(UnknownObjectError):
            service.removal_plan(RED, RemovalScope.THEME_AND_OBJECTS)


@pytest.fixture
def files_stay(service: EditorService, monkeypatch: pytest.MonkeyPatch) -> None:
    """Removals leave the files where they are and record nothing, so only the view changes."""

    def take_out(view: CatalogView, entries: list[ObjectEntry]) -> list[Removal]:
        return []

    monkeypatch.setattr(service.removals, "take_out", take_out)


@pytest.mark.usefixtures("files_stay")
class TestSnapshotScenario:
    """A request reads the view and the state from one snapshot, even while objects leave the library."""

    def test_a_snapshot_keeps_its_view_through_a_removal(self, service: EditorService, selection: int) -> None:
        before = service.snapshot(selection)
        service.remove_from_library(TOWER, RemovalScope.OBJECT, origin=ME)
        after = service.snapshot(selection)
        assert TOWER in before.view.objects and TOWER in before.state.objects
        assert TOWER not in after.view.objects and TOWER not in after.state.objects
        for snapshot in (before, after):
            assert set(snapshot.state.objects) == set(snapshot.view.objects)

    def test_a_removed_object_is_unknown_to_later_snapshots(self, service: EditorService, selection: int) -> None:
        service.remove_from_library(CASTLE, RemovalScope.OBJECT, origin=ME)
        snapshot = service.snapshot(selection)
        assert snapshot.view.object(TOWER).key == TOWER
        with pytest.raises(UnknownObjectError):
            snapshot.view.theme(CASTLE)
        with pytest.raises(UnknownObjectError):
            snapshot.view.object(CASTLE)
        with pytest.raises(UnknownObjectError):
            service.remove_from_library(CASTLE, RemovalScope.OBJECT, origin=ME)

    def test_combining_reads_one_view(self, service: EditorService, selection: int) -> None:
        service.decide_objects(selection, {TOWER: Decision.KEEP}, origin=ME)
        service.remove_from_library(TOWER, RemovalScope.OBJECT, origin=ME)
        combination = service.combination(selection, selection, Operation.UNION)
        preview = service.combination_snapshot(combination)
        assert set(preview.state.objects) == set(preview.view.objects)


class TestCustomThemeScenario:
    """Builds a theme of yours, keeps it in two selections, undoes a change and deletes it."""

    def test_a_kept_theme_of_yours_keeps_its_members(self, service: EditorService, selection: int) -> None:
        key = service.themes.create("Village", origin=ME).key
        assert service.snapshot(selection).state.objects[TOWER].state == State.UNDECIDED
        service.themes.change(key, {TOWER: True}, origin=ME)
        service.decide_theme(selection, key, Decision.KEEP, origin=ME)
        state = service.snapshot(selection).state
        assert state.objects[TOWER] == Resolution(state=State.KEEP, origin=Origin.THEME)
        assert state.objects[RED].state == State.UNDECIDED

    def test_changes_are_reported_to_every_selection(
        self, service: EditorService, listener: RecordingListener, selection: int
    ) -> None:
        key = service.themes.create("Village", origin=ME).key
        service.themes.change(key, {TOWER: True}, origin=OTHER)
        service.themes.rename(key, "Mountain village", origin=ME)
        service.themes.set_icon(key, TOWER, origin=ME)
        assert listener.changes == [
            Change(kind=ChangeKind.CUSTOM_THEMES, selection=ALL_SELECTIONS, keys=(key,), origin=origin)
            for origin in (ME, OTHER, ME, ME)
        ]
        assert service.view.theme(key).name == "Mountain village"

    def test_undo_keeps_what_changed_again_since(self, service: EditorService, listener: RecordingListener) -> None:
        key = service.themes.create("Village", origin=ME).key
        previous = service.themes.change(key, {TOWER: True, RED: True}, origin=ME)
        assert previous == {TOWER: False, RED: False}
        service.themes.change(key, {RED: False}, origin=OTHER)
        listener.changes.clear()
        reversals = {member: MembershipReversal(restore=was, expected=True) for member, was in previous.items()}
        outcome = service.themes.restore(key, reversals, origin=ME)
        assert outcome == RestoreOutcome(restored=(TOWER,), skipped=(RED,))
        assert service.view.theme(key).members == []
        assert len(listener.changes) == 1

    def test_deleting_clears_every_selection(self, service: EditorService, selection: int) -> None:
        other = service.create("City", origin=ME).identifier
        key = service.themes.create("Village", origin=ME).key
        service.themes.change(key, {TOWER: True}, origin=ME)
        for chosen in (selection, other):
            service.decide_theme(chosen, key, Decision.KEEP, origin=ME)
        service.themes.delete(key, origin=ME)
        for chosen in (selection, other):
            assert service.decisions.theme_decisions(chosen) == {}
            assert service.snapshot(chosen).state.objects[TOWER].state == State.UNDECIDED
        with pytest.raises(UnknownObjectError):
            service.view.theme(key)
        with pytest.raises(UnknownCustomThemeError):
            service.themes.delete(key, origin=ME)

    def test_only_scenery_joins_and_refusals_change_nothing(
        self, service: EditorService, listener: RecordingListener
    ) -> None:
        key = service.themes.create("Village", origin=ME).key
        listener.changes.clear()
        with pytest.raises(NotThemeableError, match="a.ride.coaster"):
            service.themes.change(key, {TOWER: True, RIDE: True}, origin=ME)
        with pytest.raises(UnknownObjectError):
            service.themes.change(key, {"json:missing": True}, origin=ME)
        with pytest.raises(IconNotMemberError):
            service.themes.set_icon(key, TOWER, origin=ME)
        assert service.view.theme(key).members == []
        assert listener.changes == []

    @pytest.mark.usefixtures("files_stay")
    def test_removed_objects_leave_themes_of_yours(self, service: EditorService) -> None:
        key = service.themes.create("Village", origin=ME).key
        service.themes.change(key, {TOWER: True, RED: True}, origin=ME)
        service.remove_from_library(TOWER, RemovalScope.OBJECT, origin=ME)
        assert service.view.theme(key).members == [RED]
        assert service.themes.store.theme(key).members == (TOWER, RED)


SHARED_GROUP = f"json:objectselector.scenery_group.{SHARED_TOKEN}"


class TestAdoptScenario:
    """Takes over a theme someone else exported, carrying the selections' decisions along."""

    def test_an_exported_group_becomes_a_theme_of_yours(
        self, service: EditorService, selection: int, shared_view: CatalogView
    ) -> None:
        service.view = shared_view
        service.decide_theme(selection, SHARED_GROUP, Decision.KEEP, origin=ME)
        adopted = service.themes.adopt(SHARED_GROUP, origin=ME)
        assert (adopted.key, adopted.name) == (custom_key(SHARED_TOKEN), "Shared village")
        assert (set(adopted.members), adopted.icon) == ({TOWER, RED}, RED)
        assert SHARED_GROUP not in service.view.themes
        assert service.decisions.theme_decisions(selection) == {adopted.key: Decision.KEEP}
        assert service.snapshot(selection).state.objects[TOWER].state == State.KEEP

    def test_other_themes_can_t_be_adopted(self, service: EditorService, shared_view: CatalogView) -> None:
        service.view = shared_view
        with pytest.raises(NotAdoptableError):
            service.themes.adopt(CASTLE, origin=ME)
