from concurrent.futures import ThreadPoolExecutor

import pytest

from objectselector.custom_palettes.keys import palette_key
from objectselector.custom_palettes.model import CustomPalette
from objectselector.custom_palettes.recipe import Adjustment, PaletteRecipe
from objectselector.custom_palettes.store import CustomPaletteStore
from objectselector.errors import CustomPaletteExistsError, UnknownCustomPaletteError
from objectselector.graphics.water_palettes import WaterPalettes
from objectselector.tokens import new_token

WARM = Adjustment(hue=0, saturation=0, lightness=0, contrast=0, warmth=30)


def fresh(name: str, start: WaterPalettes, recipe: PaletteRecipe) -> CustomPalette:
    return CustomPalette(token=new_token(), name=name, start_name="Blue water", start=start, recipe=recipe)


class TestPaletteScenario:
    """Creates, renames, edits and deletes palettes of yours."""

    def test_palettes_are_listed_by_name(
        self, custom_palettes: CustomPaletteStore, start_palettes: WaterPalettes, blank: PaletteRecipe
    ) -> None:
        autumn = custom_palettes.create(fresh("Autumn", start_palettes, blank))
        custom_palettes.create(fresh("moonlit", start_palettes, blank))
        assert [palette.name for palette in custom_palettes.palettes()] == ["Autumn", "moonlit"]
        assert custom_palettes.palette(autumn.key) == autumn
        assert autumn.palettes == start_palettes

    def test_names_are_unique_ignoring_case(
        self, custom_palettes: CustomPaletteStore, start_palettes: WaterPalettes, blank: PaletteRecipe
    ) -> None:
        autumn = custom_palettes.create(fresh("Autumn", start_palettes, blank))
        moonlit = custom_palettes.create(fresh("Moonlit", start_palettes, blank))
        with pytest.raises(CustomPaletteExistsError):
            custom_palettes.create(fresh("AUTUMN", start_palettes, blank))
        with pytest.raises(CustomPaletteExistsError):
            custom_palettes.rename(moonlit.key, "autumn")
        assert custom_palettes.rename(autumn.key, "Golden autumn").name == "Golden autumn"

    def test_recipes_are_saved(
        self, custom_palettes: CustomPaletteStore, start_palettes: WaterPalettes, blank: PaletteRecipe
    ) -> None:
        autumn = custom_palettes.create(fresh("Autumn", start_palettes, blank))
        warmer = blank.model_copy(update={"whole": WARM})
        assert custom_palettes.save_recipe(autumn.key, warmer).recipe == warmer
        assert custom_palettes.palette(autumn.key).palettes != start_palettes

    def test_deleted_and_unknown_palettes_are_refused(
        self, custom_palettes: CustomPaletteStore, start_palettes: WaterPalettes, blank: PaletteRecipe
    ) -> None:
        autumn = custom_palettes.create(fresh("Autumn", start_palettes, blank))
        custom_palettes.delete(autumn.key)
        assert not custom_palettes.palettes()
        for key in (autumn.key, "json:rct2.water.wtrcyan", palette_key(new_token())):
            with pytest.raises(UnknownCustomPaletteError):
                custom_palettes.palette(key)


def test_threads_can_save_at_the_same_time(
    custom_palettes: CustomPaletteStore, start_palettes: WaterPalettes, blank: PaletteRecipe
) -> None:
    """The web server saves recipes from several requests at once, all through one store."""
    keys = [custom_palettes.create(fresh(f"Palette {number}", start_palettes, blank)).key for number in range(4)]

    def work(key: str) -> int:
        for warmth in range(30):
            recipe = blank.model_copy(update={"whole": WARM.model_copy(update={"warmth": warmth})})
            custom_palettes.save_recipe(key, recipe)
            custom_palettes.palettes()
        return custom_palettes.palette(key).recipe.whole.warmth

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(work, keys)) == [29] * 4
