from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector.browse.view import CatalogView
from objectselector.decisions.model import Decision
from objectselector.formats.park.container import ChunkId, read_park
from objectselector.formats.park.objects_chunk import read_object_list
from objectselector.objects.reference import JsonReference, ObjectReference


class MissingMembers(StrEnum):
    """What to record for objects a kept theme lists but the park leaves out."""

    REJECT = "reject"
    THEME = "theme"
    UNDECIDED = "undecided"


MISSING_DECISIONS: Final[dict[MissingMembers, Decision | None]] = {
    MissingMembers.REJECT: Decision.REJECT,
    MissingMembers.THEME: None,
    MissingMembers.UNDECIDED: Decision.UNDECIDED,
}


class ImportReport(BaseModel):
    """What an import found: kept themes, objects kept one by one, missing theme objects and unknown objects."""

    model_config = ConfigDict(frozen=True)

    kept_themes: int
    kept_objects: int
    inherited_objects: int
    missing_members: int
    unknown: list[str]


class ImportedSelection(BaseModel):
    model_config = ConfigDict(frozen=True)

    themes: dict[str, Decision]
    objects: dict[str, Decision]
    report: ImportReport


def reference_name(reference: ObjectReference) -> str:
    if isinstance(reference, JsonReference):
        return reference.identifier
    return reference.descriptor.identifier


def present_objects(view: CatalogView, park: bytes) -> tuple[set[str], list[str]]:
    """Objects the park loads, as catalog keys, plus the names of the ones the catalog doesn't know."""
    object_list = read_object_list(read_park(park).chunk(ChunkId.OBJECTS))
    present: set[str] = set()
    unknown: list[str] = []
    for object_type, slots in object_list.lists.items():
        for slot in slots:
            if slot is None:
                continue
            key = view.resolve(slot, object_type)
            if key is None:
                unknown.append(reference_name(slot))
            else:
                present.add(key)
    return present, sorted(set(unknown))


def import_park(view: CatalogView, park: bytes, missing: MissingMembers) -> ImportedSelection:
    """Turns a park's object list into decisions that load the same objects.

    Every scenery group in the park becomes a kept theme. Objects one of those themes lists follow the theme;
    other objects are kept one by one. Objects a kept theme lists but the park leaves out are handled as
    ``missing`` says, so by default the import reproduces the park exactly.
    """
    present, unknown = present_objects(view, park)
    themes = {key: Decision.KEEP for key in present if key in view.themes}
    objects: dict[str, Decision] = {}
    inherited = 0
    for key in present - themes.keys():
        if any(theme in themes for theme in view.objects[key].themes):
            inherited += 1
        else:
            objects[key] = Decision.KEEP
    absent = {member for theme in themes for member in view.themes[theme].members} - present
    decision = MISSING_DECISIONS[missing]
    if decision is not None:
        objects.update(dict.fromkeys(absent, decision))
    report = ImportReport(
        kept_themes=len(themes),
        kept_objects=len(present) - len(themes) - inherited,
        inherited_objects=inherited,
        missing_members=len(absent),
        unknown=unknown,
    )
    return ImportedSelection(themes=themes, objects=objects, report=report)
