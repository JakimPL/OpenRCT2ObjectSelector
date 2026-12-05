from enum import StrEnum
from typing import Final

from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.catalog.details.model import WaterDetails
from objectselector.catalog.record import SourceKind
from objectselector.graphics.water_palettes import WaterPalettes
from objectselector.objects.types import ObjectType


class PaletteSource(StrEnum):
    """Where a palette comes from: shipped with OpenRCT2, added to the object folder, or made in the editor."""

    BUILT_IN = "built_in"
    CUSTOM = "custom"
    YOURS = "yours"


SOURCE_ORDER: Final = (PaletteSource.YOURS, PaletteSource.BUILT_IN, PaletteSource.CUSTOM)


def palette_source(entry: ObjectEntry) -> PaletteSource:
    if entry.made_here:
        return PaletteSource.YOURS
    return PaletteSource.BUILT_IN if entry.record.source == SourceKind.BUILT_IN else PaletteSource.CUSTOM


def palettes_of(entry: ObjectEntry) -> WaterPalettes | None:
    """The colors a water object gives the park, or ``None`` when the catalog couldn't read them."""
    details = entry.record.details
    return details.palettes if isinstance(details, WaterDetails) else None


def is_adoptable(view: CatalogView, entry: ObjectEntry) -> bool:
    """Whether the water object was exported by the selector for a palette that isn't stored here."""
    return entry.key in view.exported.palettes and not entry.made_here


def palette_keys(view: CatalogView) -> list[str]:
    """Every water object with readable colors: palettes of yours first, then built-in and custom ones, by name."""
    waters = [
        entry
        for entry in view.objects.values()
        if entry.object_type == ObjectType.WATER and palettes_of(entry) is not None
    ]
    waters.sort(key=lambda entry: (SOURCE_ORDER.index(palette_source(entry)), entry.name.lower()))
    return [entry.key for entry in waters]
