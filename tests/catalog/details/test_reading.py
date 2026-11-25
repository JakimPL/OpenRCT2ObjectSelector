from pydantic import JsonValue

from objectselector.catalog.details.model import SupportType, TerrainSurfaceDetails, WaterDetails
from objectselector.catalog.details.paths import json_railings, json_surface
from objectselector.catalog.details.reading import json_details
from objectselector.catalog.details.terrain import json_terrain_surface
from objectselector.catalog.details.water import json_water
from objectselector.objects.types import ObjectType


def test_surface_reads_queue_and_editor_flags() -> None:
    details = json_surface({"isQueue": True})
    assert (details.is_queue, details.editor_only, details.support_type) == (True, False, None)


def test_railings_use_box_supports_unless_poles_are_named() -> None:
    assert json_railings({"supportType": "pole"}).support_type == SupportType.POLE
    assert json_railings({}).support_type == SupportType.BOX


def test_terrain_preview_uses_the_special_entry_for_a_flat_single_tile() -> None:
    properties: dict[str, JsonValue] = {
        "smoothWithSelf": True,
        "special": [
            {"index": 4, "underground": True},
            {"index": 3, "length": 2},
            {"index": 5, "length": 1, "rotation": 0},
        ],
    }
    assert json_terrain_surface(properties) == TerrainSurfaceDetails(
        kind="terrain_surface", smooths=True, preview_entry=5
    )


def test_terrain_preview_falls_back_to_the_default_entry() -> None:
    assert json_terrain_surface({"default": {"normal": 2, "grid": 3}}).preview_entry == 2
    assert json_terrain_surface({}).preview_entry == 0


def test_water_reads_wave_colors_and_skips_malformed_ones() -> None:
    properties: dict[str, JsonValue] = {
        "palettes": {"waves-0": {"index": 16, "colours": ["#102030", "blue", "#FFFFFF"]}}
    }
    assert json_water(properties) == WaterDetails(kind="water", colors=((16, 32, 48), (255, 255, 255)))


def test_types_without_special_facts_have_no_details() -> None:
    assert json_details(ObjectType.SMALL_SCENERY, {"height": 3}) is None
