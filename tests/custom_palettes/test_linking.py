from objectselector.browse.view import CatalogView
from objectselector.custom_palettes.linking import with_custom_palettes
from objectselector.custom_palettes.model import CustomPalette
from objectselector.custom_palettes.recipe import PaletteRecipe
from objectselector.graphics.water_palettes import WaterPalettes
from objectselector.objects.types import ObjectType
from tests.fixtures.palettes import BLUE_WATER, SHARED_PALETTE, SHARED_PALETTE_TOKEN

TOKEN = "0123456789abcdef0123456789abcdef"


def palette(token: str, name: str, start: WaterPalettes, recipe: PaletteRecipe) -> CustomPalette:
    return CustomPalette(token=token, name=name, start_name="Blue water", start=start, recipe=recipe)


def test_palettes_of_yours_are_listed_as_water_objects(
    water_view: CatalogView, start_palettes: WaterPalettes, blank: PaletteRecipe
) -> None:
    autumn = palette(TOKEN, "Autumn", start_palettes, blank)
    linked = with_custom_palettes(water_view, [autumn])
    entry = linked.object(autumn.key)
    assert entry.object_type == ObjectType.WATER
    assert entry.name == "Autumn"
    assert linked.color_set(autumn.key) == [autumn.key]
    assert linked.records[entry.path] == entry.record
    assert not linked.removable(autumn.key)
    assert linked.removable(BLUE_WATER)


def test_a_stored_palette_stands_in_for_its_exported_file(
    water_view: CatalogView, start_palettes: WaterPalettes, blank: PaletteRecipe
) -> None:
    linked = with_custom_palettes(water_view, [palette(SHARED_PALETTE_TOKEN, "Lake of mine", start_palettes, blank)])
    assert linked.object(SHARED_PALETTE).name == "Lake of mine"
    assert with_custom_palettes(linked, []).object(SHARED_PALETTE).name == "Shared lake"


def test_deleted_palettes_leave_the_view(
    water_view: CatalogView, start_palettes: WaterPalettes, blank: PaletteRecipe
) -> None:
    autumn = palette(TOKEN, "Autumn", start_palettes, blank)
    linked = with_custom_palettes(with_custom_palettes(water_view, [autumn]), [])
    assert autumn.key not in linked.objects
    assert autumn.key not in linked.sets
    assert linked.records.keys() == water_view.records.keys()
    assert autumn.key not in water_view.objects
