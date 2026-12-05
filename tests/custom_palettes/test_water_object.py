import io
import json
import zipfile

from objectselector.catalog.details.water import json_water
from objectselector.custom_palettes.water_object import hex_color, water_file
from objectselector.formats.parkobj.reader import parse_manifest
from objectselector.graphics.water_palettes import WaterPalettes
from objectselector.objects.types import ObjectType

TOKEN = "0123456789abcdef0123456789abcdef"


def manifest_of(data: bytes) -> dict[str, object]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.namelist() == ["object.json"]
        loaded: dict[str, object] = json.loads(archive.read("object.json"))
    return loaded


def test_the_water_object_reads_back_as_the_same_palettes(start_palettes: WaterPalettes) -> None:
    data = water_file(TOKEN, "Autumn", start_palettes)
    manifest = parse_manifest(json.dumps(manifest_of(data)).encode("utf-8"))
    assert manifest.identifier == f"objectselector.water.{TOKEN}"
    assert manifest.object_type == ObjectType.WATER
    assert manifest.strings == {"name": {"en-GB": "Autumn"}}
    assert json_water(manifest.properties).palettes == start_palettes


def test_palettes_are_listed_in_the_order_the_game_loads_them(start_palettes: WaterPalettes) -> None:
    properties = manifest_of(water_file(TOKEN, "Autumn", start_palettes))["properties"]
    assert isinstance(properties, dict)
    assert list(properties["palettes"]) == [
        "general",
        "waves-0",
        "waves-1",
        "waves-2",
        "sparkles-0",
        "sparkles-1",
        "sparkles-2",
    ]


def test_the_same_palette_gives_the_same_bytes(start_palettes: WaterPalettes) -> None:
    assert water_file(TOKEN, "Autumn", start_palettes) == water_file(TOKEN, "Autumn", start_palettes)


def test_colors_are_written_as_six_hex_digits() -> None:
    assert hex_color((1, 171, 255)) == "#01ABFF"
