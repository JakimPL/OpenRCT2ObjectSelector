from typing import Final

from objectselector.graphics.gx import GxArchive
from objectselector.graphics.palette import PALETTE_SIZE

FIRST_MAP_ENTRY: Final = 10
COLOR_COUNT: Final = 74
SHADE_OFFSETS: Final = (243, 245, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254)

type ColorMap = tuple[int, ...]


def color_maps(archive: GxArchive) -> tuple[ColorMap, ...]:
    """Reads, for each of the game's 74 ride and scenery colors, the 12 palette indices that make its shades.

    OpenRCT2 keeps one 256-entry remap table per color in its palette file, from entry 10 on; the shades a color
    paints with sit at the primary remap positions of that table.

    Raises:
        ValueError: the archive holds fewer color maps than the game uses.
    """
    if len(archive) < FIRST_MAP_ENTRY + COLOR_COUNT:
        raise ValueError(f"the palette file holds {len(archive)} entries, fewer than the game's color maps need")
    maps: list[ColorMap] = []
    for color in range(COLOR_COUNT):
        element = archive.elements[FIRST_MAP_ENTRY + color]
        table = archive.data[element.offset : element.offset + PALETTE_SIZE]
        maps.append(tuple(table[offset] for offset in SHADE_OFFSETS))
    return tuple(maps)
