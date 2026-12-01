from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from objectselector.browse.view import CatalogView, CustomThemeEntry
from objectselector.custom_themes.installation import TabInstaller
from objectselector.custom_themes.keys import custom_key
from objectselector.graphics.sprite import Sprite
from tests.fixtures.views import VILLAGE_TOKEN


class OnePicture:
    """Gives every object file the same picture, in place of decoding images from the catalog."""

    def picture(self, path: str) -> Sprite | None:
        return Sprite(pixels=np.full((3, 3), 10, dtype=np.uint8), x_offset=0, y_offset=0)


@pytest.fixture
def installer(tmp_path: Path) -> TabInstaller:
    return TabInstaller(tmp_path / "object" / "objectselector", OnePicture())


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
        assert installer.path(village).is_file()
        assert installer.path(village).name == f"objectselector.scenery_group.{VILLAGE_TOKEN}.parkobj"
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
        before = installer.path(village).read_bytes()
        renamed = replace(village, name="Hamlet")
        assert installer.install([renamed], village_view) == ["Hamlet"]
        assert installer.path(renamed) == installer.path(village)
        assert installer.path(village).read_bytes() != before

    def test_an_empty_theme_has_no_tab(
        self, installer: TabInstaller, village: CustomThemeEntry, village_view: CatalogView
    ) -> None:
        empty = replace(village, members=[], icon=None, icon_path=None)
        assert installer.install([empty], village_view) == []
        assert not installer.path(empty).exists()
