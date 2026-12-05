from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest

from objectselector.browse.view import CatalogView, CustomThemeEntry
from objectselector.custom_themes.installation import TabInstaller
from objectselector.custom_themes.keys import custom_key
from objectselector.custom_themes.linking import with_custom_themes
from objectselector.custom_themes.model import CustomTheme
from objectselector.export.generated import GeneratedWriter
from tests.conftest import FixedPictures
from tests.fixtures.views import SHARED_TOKEN, VILLAGE_TOKEN


@pytest.fixture
def installer(tmp_path: Path, pictures: FixedPictures) -> TabInstaller:
    return TabInstaller(tmp_path / "object" / "objectselector", pictures, GeneratedWriter())


@pytest.fixture
def village(village_view: CatalogView) -> CustomThemeEntry:
    theme = village_view.theme(custom_key(VILLAGE_TOKEN))
    assert isinstance(theme, CustomThemeEntry)
    return theme


class TestInstallScenario:
    """Installs a theme's tab, leaves it alone while nothing changes, and rewrites it after a change."""

    def test_a_missing_tab_is_written(
        self, installer: TabInstaller, village: CustomThemeEntry, village_view: CatalogView
    ) -> None:
        assert installer.pending([village], village_view) == ["Village"]
        assert installer.install([village], village_view) == ["Village"]
        path = installer.path(village, village_view)
        assert path.is_file()
        assert path == installer.directory / f"objectselector.scenery_group.{VILLAGE_TOKEN}.parkobj"
        assert not list(installer.directory.glob("*.partial"))

    def test_an_unchanged_tab_stays(
        self, installer: TabInstaller, village: CustomThemeEntry, village_view: CatalogView
    ) -> None:
        installer.install([village], village_view)
        assert installer.pending([village], village_view) == []
        assert installer.install([village], village_view) == []

    def test_a_changed_theme_is_written_again(
        self, installer: TabInstaller, village: CustomThemeEntry, village_view: CatalogView
    ) -> None:
        installer.install([village], village_view)
        path = installer.path(village, village_view)
        before = path.read_bytes()
        renamed = replace(village, name="Hamlet")
        assert installer.install([renamed], village_view) == ["Hamlet"]
        assert installer.path(renamed, village_view) == path
        assert path.read_bytes() != before

    def test_an_empty_theme_has_no_tab(
        self, installer: TabInstaller, village: CustomThemeEntry, village_view: CatalogView
    ) -> None:
        empty = replace(village, members=[], icon=None, icon_path=None)
        assert installer.install([empty], village_view) == []
        assert not installer.path(empty, village_view).exists()

    def test_exports_running_at_once_write_one_tab(
        self, installer: TabInstaller, village: CustomThemeEntry, village_view: CatalogView
    ) -> None:
        with ThreadPoolExecutor(max_workers=8) as pool:
            written = list(pool.map(lambda _: installer.install([village], village_view), range(16)))
        assert sum(len(names) for names in written) == 1
        assert installer.path(village, village_view).is_file()


def test_a_theme_taken_over_from_a_file_keeps_that_file(installer: TabInstaller, shared_view: CatalogView) -> None:
    stored = CustomTheme(token=SHARED_TOKEN, name="Shared village", icon=None, members=())
    theme = with_custom_themes(shared_view, [stored]).theme(custom_key(SHARED_TOKEN))
    assert isinstance(theme, CustomThemeEntry)
    assert installer.path(theme, shared_view) == Path("objectselector/shared.parkobj")
