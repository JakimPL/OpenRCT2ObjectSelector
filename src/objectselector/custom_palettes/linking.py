from dataclasses import replace
from typing import Final

from objectselector.browse.view import SYNTHESIZED_PATH_PREFIX, CatalogView, ObjectEntry
from objectselector.catalog.details.model import WaterDetails
from objectselector.catalog.record import FileFormat, FileStamp, ObjectRecord, SourceKind, bare_record
from objectselector.custom_palettes.keys import palette_reference, token_of_key
from objectselector.custom_palettes.model import CustomPalette
from objectselector.objects.types import ObjectType
from objectselector.quality.report import QualityReport

CLEAN_REPORT: Final = QualityReport(issues=(), metrics=None)


def palette_path(token: str) -> str:
    """The stand-in path of a palette of yours, which lives in the user's data rather than in a file of its own."""
    return f"{SYNTHESIZED_PATH_PREFIX}palette:{token}"


def palette_record(palette: CustomPalette) -> ObjectRecord:
    """The palette described as a water object, so decisions, listings and park exports treat it like one."""
    stamp = FileStamp(path=palette_path(palette.token), size=0, modified=0.0)
    return bare_record(stamp, SourceKind.CUSTOM, FileFormat.PARKOBJ).model_copy(
        update={
            "object_type": ObjectType.WATER,
            "reference": palette_reference(palette.token),
            "name": palette.name,
            "details": WaterDetails(kind="water", palettes=palette.palettes),
        }
    )


def palette_entry(palette: CustomPalette) -> ObjectEntry:
    record = palette_record(palette)
    return ObjectEntry(
        key=palette.key,
        record=record,
        reference=palette_reference(palette.token),
        files=[record.path],
        quality=CLEAN_REPORT,
        set_key=palette.key,
        themes=[],
    )


def with_custom_palettes(view: CatalogView, palettes: list[CustomPalette]) -> CatalogView:
    """A copy of the view whose palettes of yours are exactly ``palettes``.

    Each stored palette stands in for the water object exported for it. An exported water object whose palette isn't
    stored, such as one shared by someone else, is listed like any water object. The old view is left untouched, for
    requests still reading it.
    """
    entries = {palette.key: palette_entry(palette) for palette in palettes}
    unmatched = {key: entry for key, entry in view.exported.palettes.items() if key not in entries}
    objects = {key: entry for key, entry in view.objects.items() if token_of_key(key) is None}
    linked = unmatched | entries
    records = {
        path: record for path, record in view.records.items() if not path.startswith(SYNTHESIZED_PATH_PREFIX)
    } | {entry.path: entry.record for entry in entries.values()}
    sets = {key: members for key, members in view.sets.items() if token_of_key(key) is None}
    return replace(
        view,
        objects=objects | linked,
        records=records,
        sets=sets | {key: [key] for key in linked},
    )
