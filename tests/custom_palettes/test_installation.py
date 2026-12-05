from pathlib import Path

import pytest

from objectselector.browse.view import CatalogView
from objectselector.custom_palettes.installation import PaletteInstaller
from objectselector.custom_palettes.linking import with_custom_palettes
from objectselector.custom_palettes.model import CustomPalette
from objectselector.custom_palettes.recipe import Adjustment, PaletteRecipe
from objectselector.export.generated import GeneratedWriter
from objectselector.graphics.water_palettes import WaterPalettes
from tests.fixtures.palettes import BLUE_WATER, SHARED_PALETTE, SHARED_PALETTE_TOKEN

TOKEN = "0123456789abcdef0123456789abcdef"
WARM = Adjustment(hue=0, saturation=0, lightness=0, contrast=0, warmth=30)


@pytest.fixture
def installer(tmp_path: Path) -> PaletteInstaller:
    return PaletteInstaller(tmp_path / "object" / "objectselector", GeneratedWriter())


def linked(view: CatalogView, token: str, start: WaterPalettes, recipe: PaletteRecipe) -> CatalogView:
    palette = CustomPalette(token=token, name="Autumn", start_name="Blue water", start=start, recipe=recipe)
    return with_custom_palettes(view, [palette])


class TestPaletteInstallScenario:
    """Installs a palette, leaves it while it is current, and rewrites it after an edit."""

    def test_a_new_palette_gets_a_file_named_after_its_token(
        self, installer: PaletteInstaller, water_view: CatalogView, start_palettes: WaterPalettes, blank: PaletteRecipe
    ) -> None:
        view = linked(water_view, TOKEN, start_palettes, blank)
        entry = view.object(f"json:objectselector.water.{TOKEN}")
        assert installer.install([entry], view) == ["Autumn"]
        assert installer.file(entry, view).path == installer.directory / f"objectselector.water.{TOKEN}.parkobj"
        assert installer.pending([entry], view) == []

    def test_an_edit_rewrites_the_file(
        self, installer: PaletteInstaller, water_view: CatalogView, start_palettes: WaterPalettes, blank: PaletteRecipe
    ) -> None:
        view = linked(water_view, TOKEN, start_palettes, blank)
        installer.install([view.object(f"json:objectselector.water.{TOKEN}")], view)
        edited = linked(water_view, TOKEN, start_palettes, blank.model_copy(update={"whole": WARM}))
        assert installer.install([edited.object(f"json:objectselector.water.{TOKEN}")], edited) == ["Autumn"]

    def test_an_adopted_palette_keeps_its_file(
        self, installer: PaletteInstaller, water_view: CatalogView, start_palettes: WaterPalettes, blank: PaletteRecipe
    ) -> None:
        view = linked(water_view, SHARED_PALETTE_TOKEN, start_palettes, blank)
        assert installer.file(view.object(SHARED_PALETTE), view).path == Path(
            f"objectselector.water.{SHARED_PALETTE_TOKEN}.parkobj"
        )

    def test_only_palettes_of_yours_are_installed(self, installer: PaletteInstaller, water_view: CatalogView) -> None:
        with pytest.raises(ValueError):
            installer.file(water_view.object(BLUE_WATER), water_view)
