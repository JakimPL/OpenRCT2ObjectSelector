from pydantic import JsonValue

from objectselector.catalog.details.reading import legacy_details
from objectselector.catalog.details.water import json_water, legacy_water
from objectselector.formats.dat.reader import read_legacy_object
from objectselector.graphics.colors import BLACK, Color
from objectselector.graphics.water_palettes import GENERAL_SIZE, SET_SIZE, standard_color
from tests.builders import dat_file, descriptor_bytes, image_table, string_table

WATER_TYPE = 9
PALETTE_FLAGS = 8
HEADER_SIZE = 16
DUCKS_HEADER = bytes(14) + bytes([1, 0])


def full_set(text: str) -> list[JsonValue]:
    return [text] * SET_SIZE


def bgr(colors: list[Color]) -> bytes:
    return bytes(channel for red, green, blue in colors for channel in (blue, green, red))


def palette_image(colors: list[Color], start: int) -> tuple[bytes, int, int, int, int, int]:
    return bgr(colors), len(colors), 0, start, 0, PALETTE_FLAGS


def legacy_water_file(header: bytes, images: list[tuple[bytes, int, int, int, int, int]]) -> bytes:
    body = header + string_table({0: "Water"}) + image_table(images)
    return dat_file(descriptor_bytes(WATER_TYPE, "WTRBLUE", 1), body)


def test_json_water_reads_every_palette() -> None:
    properties: dict[str, JsonValue] = {
        "allowDucks": True,
        "palettes": {
            "general": {"index": 10, "colours": ["#102030", "#405060"]},
            "waves-0": {"index": 16, "colours": full_set("#010203")},
            "waves-2": {"index": 48, "colours": full_set("#0A0B0C")},
            "sparkles-1": {"index": 96, "colours": full_set("#FFFFFF")},
        },
    }
    palettes = json_water(properties).palettes
    assert palettes.general[:2] == ((16, 32, 48), (64, 80, 96))
    assert palettes.general[2] == standard_color(12)
    assert len(palettes.general) == GENERAL_SIZE
    assert palettes.waves[0][0] == (1, 2, 3)
    assert palettes.waves[2][-1] == (10, 11, 12)
    assert palettes.sparkles[1][0] == (255, 255, 255)
    assert palettes.allow_ducks


def test_json_water_turns_unreadable_colors_black_like_the_game() -> None:
    properties: dict[str, JsonValue] = {
        "palettes": {
            "general": {"index": 10, "colours": ["blue", 7]},
            "waves-0": {"index": 16, "colours": ["#12345", "#123456"]},
        }
    }
    palettes = json_water(properties).palettes
    assert palettes.general[:2] == (BLACK, BLACK)
    assert palettes.waves[0][:2] == (BLACK, (18, 52, 86))
    assert palettes.waves[0][2:] == (BLACK,) * (SET_SIZE - 2)


def test_json_water_without_palettes_keeps_the_standard_colors() -> None:
    palettes = json_water({}).palettes
    assert palettes.general[0] == standard_color(10)
    assert palettes.sparkles == ((BLACK,) * SET_SIZE,) * 3
    assert not palettes.allow_ducks


def test_json_water_places_a_general_palette_that_starts_later() -> None:
    properties: dict[str, JsonValue] = {"palettes": {"general": {"index": 20, "colours": ["#FF0000"]}}}
    palettes = json_water(properties).palettes
    assert palettes.general[9] == standard_color(19)
    assert palettes.general[10] == (255, 0, 0)


def test_legacy_water_reads_the_seven_palette_images_in_order() -> None:
    images = [palette_image([(1, 2, 3), (4, 5, 6)], 10)]
    images += [palette_image([(level, 0, 0)] * SET_SIZE, 16 * (level + 1)) for level in range(3)]
    images += [palette_image([(0, level, 0)] * SET_SIZE, 80 + 16 * level) for level in range(3)]
    palettes = legacy_water(read_legacy_object(legacy_water_file(DUCKS_HEADER, images))).palettes
    assert palettes.general[:2] == ((1, 2, 3), (4, 5, 6))
    assert [colors[0] for colors in palettes.waves] == [(0, 0, 0), (1, 0, 0), (2, 0, 0)]
    assert [colors[0] for colors in palettes.sparkles] == [(0, 0, 0), (0, 1, 0), (0, 2, 0)]
    assert palettes.allow_ducks


def test_legacy_water_with_missing_images_fills_the_gaps() -> None:
    legacy = read_legacy_object(legacy_water_file(bytes(HEADER_SIZE), [palette_image([(9, 9, 9)], 10)]))
    palettes = legacy_water(legacy).palettes
    assert palettes.general[0] == (9, 9, 9)
    assert palettes.waves[0] == (BLACK,) * SET_SIZE
    assert not palettes.allow_ducks


def test_legacy_water_is_read_through_the_type_table() -> None:
    legacy = read_legacy_object(legacy_water_file(bytes(HEADER_SIZE), []))
    assert legacy_details(legacy) == legacy_water(legacy)
