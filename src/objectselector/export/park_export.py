from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from objectselector import messages
from objectselector.errors import DestinationExistsError, ObjectLimitError
from objectselector.export.limits import OBJECT_LIMITS, PARK_FILE_TYPES, SINGLE
from objectselector.formats.park.container import ChunkId, read_park, write_park
from objectselector.formats.park.objects_chunk import ObjectList, ObjectSlot, read_object_list, write_object_list
from objectselector.objects.reference import ObjectReference
from objectselector.objects.types import ObjectType


@dataclass(frozen=True)
class ExportReport:
    """What an export changed: objects added per type, ones the template already had, and unsaveable ones."""

    added: dict[ObjectType, int]
    already_present: int
    skipped: int

    @property
    def added_total(self) -> int:
        return sum(self.added.values())


def merge_type(
    slots: tuple[ObjectSlot, ...], additions: list[ObjectReference], object_type: ObjectType
) -> tuple[ObjectSlot, ...]:
    """Appends new objects after the template's slots; a single-object type takes the last chosen object instead."""
    if OBJECT_LIMITS[object_type] == SINGLE and additions:
        return (additions[-1],)
    return slots + tuple(additions)


def check_limits(lists: dict[ObjectType, tuple[ObjectSlot, ...]]) -> None:
    exceeded = [
        messages.OBJECT_LIMIT_DETAIL.format(
            object_type=object_type.value, count=len(slots), limit=OBJECT_LIMITS[object_type]
        )
        for object_type, slots in lists.items()
        if len(slots) > OBJECT_LIMITS[object_type]
    ]
    if exceeded:
        raise ObjectLimitError("; ".join(exceeded))


def merge_selection(object_list: ObjectList, selection: Sequence[ObjectReference]) -> tuple[ObjectList, ExportReport]:
    """Adds the selection to a park's object list, keeping every slot the template's map may refer to."""
    present = object_list.keys()
    additions: dict[ObjectType, list[ObjectReference]] = {}
    already_present = 0
    skipped = 0
    for reference in selection:
        object_type = reference.object_type
        if object_type not in PARK_FILE_TYPES:
            skipped += 1
        elif reference.key in present:
            already_present += 1
        else:
            present.add(reference.key)
            additions.setdefault(object_type, []).append(reference)
    lists = dict(object_list.lists)
    for object_type, references in additions.items():
        lists[object_type] = merge_type(lists.get(object_type, ()), references, object_type)
    check_limits(lists)
    report = ExportReport(
        added={object_type: len(references) for object_type, references in additions.items()},
        already_present=already_present,
        skipped=skipped,
    )
    return ObjectList(lists=lists), report


def export_park(
    *, template: Path, destination: Path, selection: Sequence[ObjectReference], overwrite: bool
) -> ExportReport:
    """Writes a copy of the template landscape whose object list also loads the selection."""
    if destination.exists() and not overwrite:
        raise DestinationExistsError(destination)
    container = read_park(template.read_bytes())
    merged, report = merge_selection(read_object_list(container.chunk(ChunkId.OBJECTS)), selection)
    updated = container.with_chunk(ChunkId.OBJECTS, write_object_list(merged))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(write_park(updated))
    return report
