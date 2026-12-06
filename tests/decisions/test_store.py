from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from objectselector.decisions.model import Decision, RestoreOutcome, Reversal
from objectselector.decisions.store import DecisionStore
from objectselector.errors import InvalidThemeDecisionError, SelectionExistsError, UnknownSelectionError
from objectselector.export.settings import ExportSettings


@pytest.fixture
def store(tmp_path: Path) -> DecisionStore:
    return DecisionStore(tmp_path / "data" / "selections.sqlite")


class TestSelectionScenario:
    """Creates selections, records decisions and removes them again."""

    def test_selections_are_named_and_unique(self, store: DecisionStore) -> None:
        park = store.create("Park")
        city = store.create("City")
        assert [item.name for item in store.selections()] == ["City", "Park"]
        assert store.rename(park.identifier, "Fantasy").name == "Fantasy"
        with pytest.raises(SelectionExistsError):
            store.create("City")
        with pytest.raises(SelectionExistsError):
            store.rename(park.identifier, "City")
        store.delete(city.identifier)
        with pytest.raises(UnknownSelectionError):
            store.selection(city.identifier)

    def test_object_and_theme_decisions_are_kept_apart(self, store: DecisionStore) -> None:
        selection = store.create("Park").identifier
        assert store.set_objects(selection, {"a": Decision.KEEP, "b": Decision.UNDECIDED}) == {"a": None, "b": None}
        assert store.set_themes(selection, {"theme": Decision.REJECT}) == {"theme": None}
        assert store.set_objects(selection, {"b": None, "a": Decision.REJECT}) == {
            "b": Decision.UNDECIDED,
            "a": Decision.KEEP,
        }
        assert store.object_decisions(selection) == {"a": Decision.REJECT}
        assert store.theme_decisions(selection) == {"theme": Decision.REJECT}

    def test_themes_take_only_keep_and_reject(self, store: DecisionStore) -> None:
        selection = store.create("Park").identifier
        with pytest.raises(InvalidThemeDecisionError):
            store.set_themes(selection, {"theme": Decision.UNDECIDED})

    def test_deleting_a_selection_drops_its_decisions(self, store: DecisionStore) -> None:
        selection = store.create("Park").identifier
        store.set_objects(selection, {"a": Decision.KEEP})
        store.delete(selection)
        again = store.create("Park").identifier
        assert store.object_decisions(again) == {}

    def test_theme_decisions_move_or_go_in_every_selection(self, store: DecisionStore) -> None:
        park = store.create("Park").identifier
        city = store.create("City").identifier
        store.set_themes(park, {"json:group": Decision.KEEP})
        store.set_themes(city, {"json:group": Decision.REJECT})
        store.set_themes(city, {"custom:theme": Decision.KEEP})
        store.set_themes(city, {"json:other": Decision.KEEP})
        store.move_theme_decisions("json:group", "custom:theme")
        assert store.theme_decisions(park) == {"custom:theme": Decision.KEEP}
        assert store.theme_decisions(city) == {"custom:theme": Decision.REJECT, "json:other": Decision.KEEP}
        store.move_theme_decisions("custom:theme", None)
        assert store.theme_decisions(park) == {}
        assert store.theme_decisions(city) == {"json:other": Decision.KEEP}

    def test_forgetting_an_object_clears_it_in_every_selection(self, store: DecisionStore) -> None:
        park, city = store.create("Forget park").identifier, store.create("Forget city").identifier
        store.set_objects(park, {"json:gone": Decision.KEEP, "json:stays": Decision.KEEP})
        store.set_objects(city, {"json:gone": Decision.REJECT})
        store.forget_object("json:gone")
        assert store.object_decisions(park) == {"json:stays": Decision.KEEP}
        assert store.object_decisions(city) == {}

    def test_writing_to_a_missing_selection_fails(self, store: DecisionStore) -> None:
        with pytest.raises(UnknownSelectionError):
            store.set_themes(42, {"theme": Decision.KEEP})


def test_threads_can_read_and_write_at_the_same_time(store: DecisionStore) -> None:
    """The web server answers several requests at once, all through one store."""
    selection = store.create("Shared").identifier
    rounds = 200

    def work(worker: int) -> list[str]:
        names = []
        for step in range(rounds):
            store.set_objects(selection, {f"json:object.{worker}.{step}": Decision.KEEP})
            names.append(store.selection(selection).name)
            store.object_decisions(selection)
        return names

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(work, range(8)))
    assert all(names == ["Shared"] * rounds for names in results)
    assert len(store.object_decisions(selection)) == 8 * rounds


class TestRestoreScenario:
    """Undo puts back an earlier decision only while nobody has changed it again."""

    def test_restore_puts_back_what_is_still_unchanged(self, store: DecisionStore) -> None:
        selection = store.create("Park").identifier
        store.set_objects(selection, {"a": Decision.KEEP, "b": Decision.KEEP})
        store.set_objects(selection, {"a": Decision.REJECT, "b": Decision.REJECT, "c": Decision.UNDECIDED})
        store.set_objects(selection, {"b": Decision.UNDECIDED})
        outcome = store.restore_objects(
            selection,
            {
                "a": Reversal(restore=Decision.KEEP, expected=Decision.REJECT),
                "b": Reversal(restore=Decision.KEEP, expected=Decision.REJECT),
                "c": Reversal(restore=None, expected=Decision.UNDECIDED),
            },
        )
        assert outcome == RestoreOutcome(restored=("a", "c"), skipped=("b",))
        assert store.object_decisions(selection) == {"a": Decision.KEEP, "b": Decision.UNDECIDED}

    def test_restoring_a_cleared_decision_expects_it_cleared(self, store: DecisionStore) -> None:
        selection = store.create("Park").identifier
        store.set_themes(selection, {"theme": Decision.KEEP})
        cleared = Reversal(restore=Decision.KEEP, expected=None)
        assert store.restore_themes(selection, {"theme": cleared}).skipped == ("theme",)
        store.set_themes(selection, {"theme": None})
        assert store.restore_themes(selection, {"theme": cleared}).restored == ("theme",)
        assert store.theme_decisions(selection) == {"theme": Decision.KEEP}

    def test_themes_are_restored_only_to_keep_or_reject(self, store: DecisionStore) -> None:
        selection = store.create("Park").identifier
        with pytest.raises(InvalidThemeDecisionError):
            store.restore_themes(selection, {"theme": Reversal(restore=Decision.UNDECIDED, expected=None)})

    def test_restoring_into_a_missing_selection_fails(self, store: DecisionStore) -> None:
        with pytest.raises(UnknownSelectionError):
            store.restore_objects(42, {"a": Reversal(restore=None, expected=None)})


class TestExportSettingsScenario:
    """Each selection keeps its own export settings, gone with the selection."""

    def test_settings_belong_to_one_selection(self, store: DecisionStore, export_settings: ExportSettings) -> None:
        park = store.create("Park").identifier
        city = store.create("City").identifier
        store.save_export_settings(park, export_settings)
        changed = export_settings.model_copy(update={"name": "Renamed"})
        store.save_export_settings(park, changed)
        assert (store.export_settings(park), store.export_settings(city)) == (changed, None)

    def test_deleting_a_selection_drops_its_settings(
        self, store: DecisionStore, export_settings: ExportSettings
    ) -> None:
        park = store.create("Park").identifier
        store.save_export_settings(park, export_settings)
        store.delete(park)
        again = store.create("Park").identifier
        assert store.export_settings(again) is None
        with pytest.raises(UnknownSelectionError):
            store.save_export_settings(again + 1, export_settings)
