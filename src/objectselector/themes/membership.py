from collections import defaultdict

from objectselector.catalog.record import LoadStatus, ObjectRecord
from objectselector.formats.parkobj.entries import LegacyEntry, NamedEntry, parse_group_entry
from objectselector.objects.reference import JsonReference
from objectselector.objects.types import ObjectType
from objectselector.similarity.grouping import ObjectGroups


class IdentifierIndex:
    """Finds the preferred copy of an object from the names scenery groups use to list their members."""

    def __init__(self, records: dict[str, ObjectRecord], groups: dict[str, ObjectGroups]) -> None:
        self.by_legacy: dict[str, set[str]] = defaultdict(set)
        self.by_identifier: dict[str, set[str]] = defaultdict(set)
        for path, record in records.items():
            if path not in groups or record.status != LoadStatus.OK:
                continue
            head = groups[path].duplicate
            if record.legacy_identifier is not None:
                self.by_legacy[record.legacy_identifier.upper()].add(head)
            if isinstance(record.reference, JsonReference):
                self.by_identifier[record.reference.identifier.lower()].add(head)

    def resolve(self, entry: str) -> set[str]:
        """A DAT group lists members by their eight-character name, a JSON group by identifier or ``$DAT:`` form."""
        match parse_group_entry(entry):
            case LegacyEntry(name=name):
                return self.by_legacy.get(name.upper(), set())
            case NamedEntry(name=name):
                return self.by_legacy.get(name.upper()) or self.by_identifier.get(name.lower()) or set()


def theme_members(records: dict[str, ObjectRecord], groups: dict[str, ObjectGroups]) -> dict[str, set[str]]:
    """Maps each scenery group (by preferred copy) to the objects it lists.

    OpenRCT2 selects exactly these objects together with the group. An object's own primary group only places it in
    that tab when the group happens to be loaded, so it doesn't make the object part of the theme.
    """
    index = IdentifierIndex(records, groups)
    heads = {item.duplicate for item in groups.values()}
    themes = {head for head in heads if records[head].object_type == ObjectType.SCENERY_GROUP}
    members: dict[str, set[str]] = {}
    for theme in themes:
        listed = {head for name in records[theme].group_members for head in index.resolve(name)}
        listed.discard(theme)
        members[theme] = listed
    return members
