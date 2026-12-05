from concurrent.futures import ThreadPoolExecutor

import pytest

from objectselector.custom_themes.keys import custom_key
from objectselector.custom_themes.model import CustomTheme, MembershipReversal
from objectselector.custom_themes.store import CustomThemeStore
from objectselector.decisions.model import RestoreOutcome
from objectselector.errors import CustomThemeExistsError, UnknownCustomThemeError
from objectselector.tokens import new_token

PINE = "json:rct2.scenery_small.tap"
FIR = "json:rct2.scenery_small.tcf"
FENCE = "dat:00000003|WFENCE  |00000000"


def fresh(name: str, members: tuple[str, ...] = ()) -> CustomTheme:
    return CustomTheme(token=new_token(), name=name, icon=None, members=members)


class TestThemeScenario:
    """Creates, renames and deletes themes of yours."""

    def test_themes_are_listed_by_name(self, custom_themes: CustomThemeStore) -> None:
        village = custom_themes.create(fresh("Village", (PINE, FIR)))
        custom_themes.create(fresh("alpine"))
        assert [theme.name for theme in custom_themes.themes()] == ["alpine", "Village"]
        assert custom_themes.theme(village.key) == village

    def test_names_are_unique_ignoring_case(self, custom_themes: CustomThemeStore) -> None:
        village = custom_themes.create(fresh("Village"))
        castle = custom_themes.create(fresh("Castle"))
        with pytest.raises(CustomThemeExistsError):
            custom_themes.create(fresh("VILLAGE"))
        with pytest.raises(CustomThemeExistsError):
            custom_themes.rename(castle.key, "village")
        assert custom_themes.rename(village.key, "Mountain village").name == "Mountain village"

    def test_deleting_drops_the_members(self, custom_themes: CustomThemeStore) -> None:
        village = custom_themes.create(fresh("Village", (PINE,)))
        custom_themes.delete(village.key)
        assert not custom_themes.themes()
        again = custom_themes.create(village)
        assert again.members == (PINE,)
        with pytest.raises(UnknownCustomThemeError):
            custom_themes.delete(custom_key(new_token()))

    def test_unknown_keys_are_refused(self, custom_themes: CustomThemeStore) -> None:
        for key in ("json:rct2.scenery_group.scgtrees", custom_key(new_token())):
            with pytest.raises(UnknownCustomThemeError):
                custom_themes.theme(key)

    def test_icon_is_remembered(self, custom_themes: CustomThemeStore) -> None:
        village = custom_themes.create(fresh("Village", (PINE, FIR)))
        assert custom_themes.set_icon(village.key, FIR).icon == FIR
        assert custom_themes.set_icon(village.key, None).icon is None


class TestMembershipScenario:
    """Adds and removes objects, then undoes the changes."""

    def test_changes_return_who_was_a_member(self, custom_themes: CustomThemeStore) -> None:
        key = custom_themes.create(fresh("Village", (PINE,))).key
        assert custom_themes.change_members(key, {FIR: True, PINE: True}) == {FIR: False, PINE: True}
        assert custom_themes.change_members(key, {FENCE: True, PINE: False}) == {FENCE: False, PINE: True}
        assert custom_themes.theme(key).members == (FIR, FENCE)

    def test_added_members_keep_their_order(self, custom_themes: CustomThemeStore) -> None:
        key = custom_themes.create(fresh("Village")).key
        custom_themes.change_members(key, {FENCE: True, PINE: True})
        custom_themes.change_members(key, {FIR: True})
        assert custom_themes.theme(key).members == (FENCE, PINE, FIR)

    def test_undo_skips_objects_changed_since(self, custom_themes: CustomThemeStore) -> None:
        key = custom_themes.create(fresh("Village")).key
        previous = custom_themes.change_members(key, {PINE: True, FIR: True})
        custom_themes.change_members(key, {FIR: False})
        reversals = {member: MembershipReversal(restore=was, expected=True) for member, was in previous.items()}
        outcome = custom_themes.restore_members(key, reversals)
        assert outcome == RestoreOutcome(restored=(PINE,), skipped=(FIR,))
        assert custom_themes.theme(key).members == ()


def test_threads_can_change_members_at_the_same_time(custom_themes: CustomThemeStore) -> None:
    """The web server answers several requests at once, all through one store."""
    key = custom_themes.create(fresh("Shared")).key
    rounds = 100

    def work(worker: int) -> None:
        for step in range(rounds):
            custom_themes.change_members(key, {f"json:object.{worker}.{step}": True})
            custom_themes.themes()

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(work, range(8)))
    assert len(custom_themes.theme(key).members) == 8 * rounds
