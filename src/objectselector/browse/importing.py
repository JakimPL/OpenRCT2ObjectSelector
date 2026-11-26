from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector.browse.park_contents import ParkContents, read_park_contents
from objectselector.browse.view import CatalogView
from objectselector.decisions.model import Decision
from objectselector.formats.park.container import read_park


class MissingMembers(StrEnum):
    """What to record for objects a kept theme lists but the import leaves out."""

    REJECT = "reject"
    THEME = "theme"
    UNDECIDED = "undecided"


class Take(StrEnum):
    """Which of a park's objects an import takes: all it loads, or only those its map and rides use."""

    LOADED = "loaded"
    IN_USE = "in_use"


class PassiveObjects(StrEnum):
    """What to record for scenery the park shows on its map but keeps out of the building menus."""

    UNDECIDED = "undecided"
    KEEP = "keep"


MISSING_DECISIONS: Final[dict[MissingMembers, Decision | None]] = {
    MissingMembers.REJECT: Decision.REJECT,
    MissingMembers.THEME: None,
    MissingMembers.UNDECIDED: Decision.UNDECIDED,
}


class ImportOptions(BaseModel):
    model_config = ConfigDict(frozen=True)

    take: Take
    passive: PassiveObjects
    missing: MissingMembers


class ImportReport(BaseModel):
    """What an import found.

    Counts of kept themes, objects kept one by one, objects following a kept theme and theme objects left out,
    then what the park itself says: how many objects it uses, how many are passive, how many loaded objects the
    import skipped for being unused, and whether ride usage could be read exactly.
    """

    model_config = ConfigDict(frozen=True)

    kept_themes: int
    kept_objects: int
    inherited_objects: int
    missing_members: int
    unknown: list[str]
    in_use: int
    passive: int
    skipped_unused: int
    rides_exact: bool


class ImportedSelection(BaseModel):
    model_config = ConfigDict(frozen=True)

    themes: dict[str, Decision]
    objects: dict[str, Decision]
    report: ImportReport


def themes_in_use(view: CatalogView, used: set[str]) -> set[str]:
    """Scenery groups have no use of their own, so a theme counts as used when one of its objects is."""
    return {key for key, theme in view.themes.items() if any(member in used for member in theme.members)}


def taken_objects(view: CatalogView, contents: ParkContents, options: ImportOptions) -> set[str]:
    """The catalog objects the import takes from the park, before passive ones are set aside."""
    loaded = {item.key for item in contents.objects if item.key is not None}
    if options.take == Take.LOADED:
        return loaded
    used = {item.key for item in contents.objects if item.key is not None and item.in_use}
    return used | (themes_in_use(view, used) & loaded)


class Decided(BaseModel):
    """The decisions an import arrives at, with the counts its report needs."""

    model_config = ConfigDict(frozen=True)

    themes: dict[str, Decision]
    objects: dict[str, Decision]
    inherited: int
    absent: int


def decide(view: CatalogView, present: set[str], set_aside: set[str], missing: MissingMembers) -> Decided:
    """Keeps the themes and objects in ``present`` and settles what kept themes would otherwise sweep in.

    Objects in ``set_aside`` that a kept theme lists get an explicit "undecided", so the theme leaves them alone.
    Other objects a kept theme lists but ``present`` lacks get the decision ``missing`` names.
    """
    themes = {key: Decision.KEEP for key in present if key in view.themes}
    covered = {key for key in present - themes.keys() if any(theme in themes for theme in view.objects[key].themes)}
    objects = dict.fromkeys(present - themes.keys() - covered, Decision.KEEP)
    listed = {member for theme in themes for member in view.themes[theme].members}
    objects.update(dict.fromkeys(listed & set_aside, Decision.UNDECIDED))
    absent = listed - present - set_aside
    decision = MISSING_DECISIONS[missing]
    if decision is not None:
        objects.update(dict.fromkeys(absent, decision))
    return Decided(themes=themes, objects=objects, inherited=len(covered), absent=len(absent))


def import_contents(view: CatalogView, contents: ParkContents, options: ImportOptions) -> ImportedSelection:
    """Turns a park's objects into decisions.

    Every taken scenery group becomes a kept theme. Taken objects one of those themes lists follow the theme;
    other taken objects are kept one by one. Passive objects are kept like the rest or, by default, left
    undecided. Objects a kept theme lists but the import did not take are handled as ``options.missing`` says.
    """
    known = [item for item in contents.objects if item.key is not None]
    loaded = {item.key for item in known if item.key is not None}
    passive = {item.key for item in known if item.key is not None and item.passive}
    taken = taken_objects(view, contents, options)
    set_aside = passive & taken if options.passive == PassiveObjects.UNDECIDED else set()
    decided = decide(view, taken - set_aside, set_aside, options.missing)
    report = ImportReport(
        kept_themes=len(decided.themes),
        kept_objects=len(taken - set_aside) - len(decided.themes) - decided.inherited,
        inherited_objects=decided.inherited,
        missing_members=decided.absent,
        unknown=sorted({item.name for item in contents.objects if item.key is None}),
        in_use=sum(1 for item in known if item.in_use),
        passive=len(passive),
        skipped_unused=len(loaded - taken),
        rides_exact=contents.usage.rides_exact,
    )
    return ImportedSelection(themes=decided.themes, objects=decided.objects, report=report)


def import_park(view: CatalogView, park: bytes, options: ImportOptions) -> ImportedSelection:
    """Reads a landscape, scenario or saved game and turns its objects into decisions."""
    return import_contents(view, read_park_contents(view, read_park(park)), options)
