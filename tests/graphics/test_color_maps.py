import pytest

from objectselector.graphics.color_maps import COLOR_COUNT, FIRST_MAP_ENTRY, SHADE_OFFSETS, color_maps
from objectselector.graphics.gx import read_gx
from tests.builders import color_map_archive


def test_each_color_reads_its_shades_from_its_remap_table() -> None:
    maps = color_maps(read_gx(color_map_archive(FIRST_MAP_ENTRY + COLOR_COUNT)))
    assert len(maps) == COLOR_COUNT
    assert maps[0] == tuple((offset + FIRST_MAP_ENTRY) % 256 for offset in SHADE_OFFSETS)
    assert maps[13][2] == maps[13][1]


def test_a_short_palette_file_is_refused() -> None:
    with pytest.raises(ValueError):
        color_maps(read_gx(color_map_archive(FIRST_MAP_ENTRY + COLOR_COUNT - 1)))
