from functools import cache
from pathlib import Path

from objectselector.custom_palettes.ride_colors import RideColorTable, ride_color_table
from objectselector.graphics.color_maps import color_maps
from objectselector.graphics.gx import read_gx


class RideColorProvider:
    """Serves the ride and scenery colors, read once from the palette file of the user's OpenRCT2 installation."""

    def __init__(self, palettes_file: Path) -> None:
        self.palettes_file = palettes_file
        self.table = cache(self.build)

    def build(self) -> RideColorTable | None:
        """Returns the color table, or ``None`` when the installation has no palette file."""
        if not self.palettes_file.is_file():
            return None
        return ride_color_table(color_maps(read_gx(self.palettes_file.read_bytes())))
