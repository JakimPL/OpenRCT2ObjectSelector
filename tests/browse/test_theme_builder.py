import pytest

from objectselector.browse.changes import ALL_SELECTIONS, Change, ChangeKind
from objectselector.browse.service import EditorService
from objectselector.custom_themes.keys import custom_key
from objectselector.custom_themes.model import MembershipReversal
from objectselector.decisions.model import Decision, Origin, Resolution, RestoreOutcome, State
from objectselector.errors import (
    IconNotMemberError,
    NotAdoptableError,
    NotThemeableError,
    UnknownCustomThemeError,
    UnknownObjectError,
)
from objectselector.library.model import RemovalScope
from tests.browse.conftest import EDITOR as ME
from tests.browse.conftest import RecordingListener
from tests.fixtures.views import SHARED_TOKEN

CASTLE = "json:a.scenery_group.castle"
RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"
RIDE = "json:a.ride.coaster"
SHARED_GROUP = f"json:objectselector.scenery_group.{SHARED_TOKEN}"
OTHER = "editor-two"


def add(service: EditorService, key: str, *members: str, origin: str = ME) -> dict[str, bool]:
    return service.yours.themes.change(key, list(members), wanted=True, all_colors=False, origin=origin)


def remove(service: EditorService, key: str, *members: str, origin: str = ME) -> dict[str, bool]:
    return service.yours.themes.change(key, list(members), wanted=False, all_colors=False, origin=origin)


class TestCustomThemeScenario:
    """Builds a theme of yours, keeps it in two selections, undoes a change and deletes it."""

    def test_a_kept_theme_of_yours_keeps_its_members(self, service: EditorService, selection: int) -> None:
        key = service.yours.themes.create("Village", origin=ME).key
        assert service.snapshot(selection).state.objects[TOWER].state == State.UNDECIDED
        add(service, key, TOWER)
        service.decide_themes(selection, {key: Decision.KEEP}, origin=ME)
        state = service.snapshot(selection).state
        assert state.objects[TOWER] == Resolution(state=State.KEEP, origin=Origin.THEME)
        assert state.objects[RED].state == State.UNDECIDED

    @pytest.mark.usefixtures("selection")
    def test_changes_are_reported_to_every_selection(self, service: EditorService, listener: RecordingListener) -> None:
        key = service.yours.themes.create("Village", origin=ME).key
        add(service, key, TOWER, origin=OTHER)
        service.yours.themes.rename(key, "Mountain village", origin=ME)
        service.yours.themes.set_icon(key, TOWER, origin=ME)
        assert listener.changes == [
            Change(kind=ChangeKind.CUSTOM_THEMES, selection=ALL_SELECTIONS, keys=(key,), origin=origin)
            for origin in (ME, OTHER, ME, ME)
        ]
        assert service.view.theme(key).name == "Mountain village"

    def test_a_whole_color_set_joins_at_once(self, service: EditorService) -> None:
        key = service.yours.themes.create("Village", origin=ME).key
        previous = service.yours.themes.change(key, [BLUE], wanted=True, all_colors=True, origin=ME)
        assert previous == {RED: False, BLUE: False}
        assert set(service.view.theme(key).members) == {RED, BLUE}

    def test_undo_keeps_what_changed_again_since(self, service: EditorService, listener: RecordingListener) -> None:
        key = service.yours.themes.create("Village", origin=ME).key
        previous = add(service, key, TOWER, RED)
        assert previous == {TOWER: False, RED: False}
        remove(service, key, RED, origin=OTHER)
        listener.changes.clear()
        reversals = {member: MembershipReversal(restore=was, expected=True) for member, was in previous.items()}
        outcome = service.yours.themes.restore(key, reversals, origin=ME)
        assert outcome == RestoreOutcome(restored=(TOWER,), skipped=(RED,))
        assert service.view.theme(key).members == []
        assert len(listener.changes) == 1

    def test_deleting_clears_every_selection(self, service: EditorService, selection: int) -> None:
        other = service.create("City", origin=ME).identifier
        key = service.yours.themes.create("Village", origin=ME).key
        add(service, key, TOWER)
        for chosen in (selection, other):
            service.decide_themes(chosen, {key: Decision.KEEP}, origin=ME)
        service.yours.themes.delete(key, origin=ME)
        for chosen in (selection, other):
            assert service.decisions.theme_decisions(chosen) == {}
            assert service.snapshot(chosen).state.objects[TOWER].state == State.UNDECIDED
        with pytest.raises(UnknownObjectError):
            service.view.theme(key)
        with pytest.raises(UnknownCustomThemeError):
            service.yours.themes.delete(key, origin=ME)

    def test_only_scenery_joins_and_refusals_change_nothing(
        self, service: EditorService, listener: RecordingListener
    ) -> None:
        key = service.yours.themes.create("Village", origin=ME).key
        listener.changes.clear()
        with pytest.raises(NotThemeableError, match="a.ride.coaster"):
            add(service, key, TOWER, RIDE)
        with pytest.raises(UnknownObjectError):
            add(service, key, "json:missing")
        with pytest.raises(IconNotMemberError):
            service.yours.themes.set_icon(key, TOWER, origin=ME)
        assert service.view.theme(key).members == []
        assert listener.changes == []

    @pytest.mark.usefixtures("files_stay")
    def test_removed_objects_leave_themes_of_yours(self, service: EditorService) -> None:
        key = service.yours.themes.create("Village", origin=ME).key
        add(service, key, TOWER, RED)
        service.remove_from_library([TOWER], RemovalScope.OBJECT, origin=ME)
        assert service.view.theme(key).members == [RED]
        assert service.yours.themes.store.theme(key).members == (TOWER, RED)


class TestAdoptScenario:
    """Takes over a theme someone else exported, carrying the selections' decisions along."""

    def test_an_exported_group_becomes_a_theme_of_yours(self, shared_service: EditorService) -> None:
        selection = shared_service.create("Park", origin=ME).identifier
        shared_service.decide_themes(selection, {SHARED_GROUP: Decision.KEEP}, origin=ME)
        adopted = shared_service.yours.themes.adopt(SHARED_GROUP, origin=ME)
        assert (adopted.key, adopted.name) == (custom_key(SHARED_TOKEN), "Shared village")
        assert (set(adopted.members), adopted.icon) == ({TOWER, RED}, RED)
        assert SHARED_GROUP not in shared_service.view.themes
        assert shared_service.decisions.theme_decisions(selection) == {adopted.key: Decision.KEEP}
        assert shared_service.snapshot(selection).state.objects[TOWER].state == State.KEEP

    def test_a_taken_name_gets_a_number(self, shared_service: EditorService) -> None:
        shared_service.yours.themes.create("shared village", origin=ME)
        shared_service.yours.themes.create("Shared village 2", origin=ME)
        assert shared_service.yours.themes.adopt(SHARED_GROUP, origin=ME).name == "Shared village 3"

    def test_other_themes_can_t_be_adopted(self, shared_service: EditorService) -> None:
        with pytest.raises(NotAdoptableError):
            shared_service.yours.themes.adopt(CASTLE, origin=ME)
