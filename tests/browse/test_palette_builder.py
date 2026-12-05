import pytest

from objectselector.browse.changes import ALL_SELECTIONS, Change, ChangeKind
from objectselector.browse.service import EditorService
from objectselector.catalog.details.model import WaterDetails
from objectselector.custom_palettes.recipe import Adjustment
from objectselector.decisions.model import Decision, State
from objectselector.errors import (
    CustomPaletteExistsError,
    NotAdoptablePaletteError,
    NotAPaletteError,
    UnknownCustomPaletteError,
)
from objectselector.graphics.water_palettes import WaterPalettes
from tests.browse.conftest import EDITOR as ME
from tests.browse.conftest import RecordingListener
from tests.fixtures.palettes import BLUE_WATER, GREEN_WATER, SHARED_PALETTE

TOWER = "json:a.scenery_small.tower"
OTHER = "editor-two"
WARM = Adjustment(hue=0, saturation=0, lightness=0, contrast=0, warmth=30)


def palettes_of(service: EditorService, key: str) -> WaterPalettes:
    details = service.view.object(key).record.details
    assert isinstance(details, WaterDetails)
    return details.palettes


class TestPaletteBuilderScenario:
    """Starts palettes of yours, edits, copies and deletes them."""

    def test_a_new_palette_starts_as_a_copy_of_its_start(
        self, palette_service: EditorService, start_palettes: WaterPalettes
    ) -> None:
        first = palette_service.yours.palettes.create(BLUE_WATER, origin=ME)
        second = palette_service.yours.palettes.create(BLUE_WATER, origin=ME)
        assert (first.name, second.name) == ("New palette", "New palette 2")
        assert first.start_name == "Blue water"
        assert palettes_of(palette_service, first.key) == start_palettes

    def test_edits_reach_the_view_and_every_page(
        self, palette_service: EditorService, listener: RecordingListener, start_palettes: WaterPalettes
    ) -> None:
        key = palette_service.yours.palettes.create(BLUE_WATER, origin=ME).key
        recipe = palette_service.yours.palettes.palette(key).recipe.model_copy(update={"whole": WARM})
        palette_service.yours.palettes.save_recipe(key, recipe, origin=OTHER)
        palette_service.yours.palettes.rename(key, "Autumn", origin=ME)
        assert palettes_of(palette_service, key) != start_palettes
        assert palette_service.view.object(key).name == "Autumn"
        assert listener.changes == [
            Change(kind=ChangeKind.CUSTOM_PALETTES, selection=ALL_SELECTIONS, keys=(key,), origin=origin)
            for origin in (ME, OTHER, ME)
        ]

    def test_copies_keep_the_edits(self, palette_service: EditorService) -> None:
        autumn = palette_service.yours.palettes.create(GREEN_WATER, origin=ME)
        recipe = autumn.recipe.model_copy(update={"whole": WARM})
        autumn = palette_service.yours.palettes.save_recipe(autumn.key, recipe, origin=ME)
        copied = palette_service.yours.palettes.copy(autumn.key, origin=ME)
        assert copied.name == "Copy of New palette"
        assert (copied.recipe, copied.start, copied.start_name) == (autumn.recipe, autumn.start, "Green water")
        assert copied.token != autumn.token
        assert palette_service.yours.palettes.copy(GREEN_WATER, origin=ME).name == "Copy of Green water"

    def test_names_stay_unique(self, palette_service: EditorService) -> None:
        first = palette_service.yours.palettes.create(BLUE_WATER, origin=ME)
        second = palette_service.yours.palettes.create(BLUE_WATER, origin=ME)
        with pytest.raises(CustomPaletteExistsError):
            palette_service.yours.palettes.rename(second.key, first.name.upper(), origin=ME)

    def test_only_water_objects_carry_a_palette(self, palette_service: EditorService) -> None:
        with pytest.raises(NotAPaletteError):
            palette_service.yours.palettes.create(TOWER, origin=ME)

    def test_deleting_forgets_the_palette_everywhere(self, palette_service: EditorService, selection: int) -> None:
        key = palette_service.yours.palettes.create(BLUE_WATER, origin=ME).key
        palette_service.decide_objects(selection, {key: Decision.KEEP}, origin=ME)
        palette_service.yours.palettes.delete(key, origin=ME)
        assert key not in palette_service.view.objects
        assert palette_service.decisions.object_decisions(selection) == {}
        with pytest.raises(UnknownCustomPaletteError):
            palette_service.yours.palettes.palette(key)


class TestAdoptScenario:
    """Takes over a palette someone else exported."""

    def test_adopting_keeps_the_identity_and_decisions(self, palette_service: EditorService, selection: int) -> None:
        palette_service.decide_objects(selection, {SHARED_PALETTE: Decision.KEEP}, origin=ME)
        adopted = palette_service.yours.palettes.adopt(SHARED_PALETTE, origin=ME)
        assert adopted.key == SHARED_PALETTE
        assert adopted.name == "Shared lake"
        assert palette_service.snapshot(selection).state.objects[SHARED_PALETTE].state == State.KEEP
        with pytest.raises(NotAdoptablePaletteError):
            palette_service.yours.palettes.adopt(SHARED_PALETTE, origin=ME)

    def test_only_exported_palettes_can_be_adopted(self, palette_service: EditorService) -> None:
        with pytest.raises(NotAdoptablePaletteError):
            palette_service.yours.palettes.adopt(BLUE_WATER, origin=ME)
