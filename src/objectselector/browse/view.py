import hashlib
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from enum import StrEnum
from functools import cached_property
from typing import Final

from objectselector.catalog.record import LoadStatus, ObjectRecord, PartKind, SourceKind
from objectselector.catalog.store import CatalogStore
from objectselector.custom_themes.keys import group_reference
from objectselector.errors import UnknownObjectError
from objectselector.objects.reference import JsonReference, LegacyReference, ObjectReference
from objectselector.objects.types import ObjectType
from objectselector.quality.report import QualityReport
from objectselector.similarity.grouping import ObjectGroups, preference
from objectselector.similarity.store import SimilarityStore
from objectselector.themes.store import ThemeStore

FILE_ID_LENGTH: Final = 16

logger = logging.getLogger(__name__)


def file_id(path: str) -> str:
    """A short stable name for a file, used in image addresses."""
    return hashlib.blake2b(path.encode("utf-8"), digest_size=FILE_ID_LENGTH // 2).hexdigest()


@dataclass
class ObjectEntry:
    """One object as the editor shows it: its preferred file plus every copy, keyed by park identity."""

    key: str
    record: ObjectRecord
    reference: ObjectReference
    files: list[str]
    quality: QualityReport
    set_key: str = ""
    themes: list[str] = field(default_factory=list)

    @property
    def path(self) -> str:
        return self.record.path

    @property
    def object_type(self) -> ObjectType:
        return self.reference.object_type

    @property
    def name(self) -> str:
        return self.record.name or self.reference.key

    @property
    def search_text(self) -> str:
        parts = [self.name, self.record.legacy_identifier or "", self.reference.key, *self.record.authors]
        return " ".join(parts).lower()


class ThemeSource(StrEnum):
    """Where a theme comes from: shipped with OpenRCT2, added to the object folder, or made in the editor."""

    BUILT_IN = "built_in"
    CUSTOM = "custom"
    YOURS = "yours"


THEME_SOURCES: Final[dict[SourceKind, ThemeSource]] = {
    SourceKind.BUILT_IN: ThemeSource.BUILT_IN,
    SourceKind.CUSTOM: ThemeSource.CUSTOM,
}


@dataclass
class ThemeEntry:
    """A scenery group and the objects it shows in its tab."""

    key: str
    object: ObjectEntry
    members: list[str]

    @property
    def name(self) -> str:
        return self.object.name

    @property
    def source(self) -> ThemeSource:
        return THEME_SOURCES[self.object.record.source]

    @property
    def reference(self) -> ObjectReference:
        return self.object.reference

    @property
    def icon_path(self) -> str | None:
        """The file whose first picture shows the theme, or ``None`` when it has no pictures."""
        return self.object.path if self.object.record.image_count else None

    @property
    def search_text(self) -> str:
        return self.object.search_text


@dataclass(frozen=True)
class CustomThemeEntry:
    """A theme the user made, as the editor shows it: only members the catalog holds, sorted by name.

    ``icon`` is the member whose picture stands for the theme; ``icon_path`` is that member's file.
    """

    key: str
    token: str
    name: str
    members: list[str]
    icon: str | None
    icon_path: str | None

    @property
    def source(self) -> ThemeSource:
        return ThemeSource.YOURS

    @property
    def reference(self) -> JsonReference:
        """The scenery group a park loads for this theme once it is exported."""
        return group_reference(self.token)

    @property
    def search_text(self) -> str:
        return self.name.lower()


type Theme = ThemeEntry | CustomThemeEntry


@dataclass
class CatalogView:
    """Everything the editor browses, loaded once into memory and indexed by object and theme keys."""

    objects: dict[str, ObjectEntry]
    sets: dict[str, list[str]]
    themes: dict[str, Theme]
    files: dict[str, str]
    broken: list[ObjectRecord]
    records: dict[str, ObjectRecord]
    neighbors_of: dict[str, list[str]]

    def object(self, key: str) -> ObjectEntry:
        """Raises:
        UnknownObjectError: the view holds no such object.
        """
        entry = self.objects.get(key)
        if entry is None:
            raise UnknownObjectError(key)
        return entry

    def theme(self, key: str) -> Theme:
        """Raises:
        UnknownObjectError: the view holds no such theme.
        """
        theme = self.themes.get(key)
        if theme is None:
            raise UnknownObjectError(key)
        return theme

    def removable(self, key: str) -> bool:
        """Whether every file of the object sits in the user's object folder, so taking it out of the library works."""
        return all(self.records[path].source == SourceKind.CUSTOM for path in self.objects[key].files)

    @cached_property
    def aliases(self) -> dict[str, str]:
        """Maps the park identity of every file, extra copies included, to the object it belongs to.

        The scenery group exported for a theme of yours maps to that theme.
        """
        index: dict[str, str] = {}
        for entry in self.objects.values():
            for path in entry.files:
                reference = self.records[path].reference
                if reference is not None:
                    index[reference.key] = entry.key
        for theme in self.themes.values():
            if isinstance(theme, CustomThemeEntry):
                index[theme.reference.key] = theme.key
        return index

    @cached_property
    def part_owners(self) -> dict[tuple[PartKind, str], list[str]]:
        """Lists, for every footpath piece, the objects that contain it."""
        owners: dict[tuple[PartKind, str], list[str]] = defaultdict(list)
        for entry in self.objects.values():
            for part in entry.record.parts:
                owners[(part.kind, part.digest)].append(entry.key)
        return owners

    def same_look(self, key: str) -> dict[PartKind, list[str]]:
        """Other objects that contain a piece of this object, grouped by the piece they share."""
        shared = {
            part.kind: [owner for owner in self.part_owners[(part.kind, part.digest)] if owner != key]
            for part in self.objects[key].record.parts
        }
        return {kind: owners for kind, owners in shared.items() if owners}

    @cached_property
    def legacy_names(self) -> dict[tuple[ObjectType, str], str]:
        """Finds objects by DAT name and type, which also matches JSON objects converted from DAT files."""
        index: dict[tuple[ObjectType, str], str] = {}
        for entry in self.objects.values():
            for path in entry.files:
                record = self.records[path]
                if record.legacy_identifier is not None:
                    index.setdefault((entry.object_type, record.legacy_identifier.upper()), entry.key)
        return index

    def resolve(self, reference: ObjectReference, object_type: ObjectType) -> str | None:
        """The object a park refers to, matched by identity first and by DAT name second.

        The type comes from the park's list the reference sits in, since some DAT entries in parks carry type numbers
        that only OpenRCT2 itself understands.
        """
        found = self.aliases.get(reference.key)
        if found is not None or not isinstance(reference, LegacyReference):
            return found
        return self.legacy_names.get((object_type, reference.descriptor.identifier.upper()))


def head_files(records: dict[str, ObjectRecord], groups: dict[str, ObjectGroups]) -> dict[str, list[str]]:
    files: dict[str, list[str]] = defaultdict(list)
    for path, item in groups.items():
        files[item.duplicate].append(path)
    for paths in files.values():
        paths.sort(key=lambda path: preference(records[path]))
    return files


def build_objects(
    records: dict[str, ObjectRecord], groups: dict[str, ObjectGroups], quality: dict[str, QualityReport]
) -> dict[str, ObjectEntry]:
    entries: dict[str, ObjectEntry] = {}
    for head, paths in head_files(records, groups).items():
        record = records[head]
        if record.reference is None:
            continue
        entries[head] = ObjectEntry(
            key=record.reference.key,
            record=record,
            reference=record.reference,
            files=paths,
            quality=quality[head],
        )
    return entries


def link_sets(by_path: dict[str, ObjectEntry], groups: dict[str, ObjectGroups]) -> dict[str, list[str]]:
    sets: dict[str, list[str]] = defaultdict(list)
    for path, entry in by_path.items():
        variant_head = by_path[groups[path].variant]
        entry.set_key = variant_head.key
        sets[variant_head.key].append(entry.key)
    return {set_key: head_first(set_key, members) for set_key, members in sets.items()}


def head_first(head: str, members: list[str]) -> list[str]:
    return [head] + sorted(member for member in members if member != head)


def link_themes(by_path: dict[str, ObjectEntry], members: dict[str, set[str]]) -> dict[str, Theme]:
    themes: dict[str, Theme] = {}
    for theme_path, items in members.items():
        theme = by_path.get(theme_path)
        if theme is None:
            continue
        member_entries = sorted((by_path[path] for path in items if path in by_path), key=lambda entry: entry.name)
        for entry in member_entries:
            entry.themes.append(theme.key)
        themes[theme.key] = ThemeEntry(key=theme.key, object=theme, members=[entry.key for entry in member_entries])
    return themes


def load_view(catalog: CatalogStore) -> CatalogView:
    """Reads the catalog database into memory; takes a few seconds for tens of thousands of objects."""
    logger.info("Loading the catalog")
    records = {record.path: record for record in catalog.records()}
    similarity = SimilarityStore(catalog.connection)
    groups = similarity.groups()
    by_path = build_objects(records, groups, catalog.quality_reports())
    sets = link_sets(by_path, groups)
    themes = link_themes(by_path, ThemeStore(catalog.connection).members())
    neighbors_of = {
        by_path[path].key: [by_path[item.path].key for item in items if item.path in by_path]
        for path, items in similarity.all_neighbors().items()
        if path in by_path
    }
    objects = {entry.key: entry for entry in by_path.values()}
    broken = [record for record in records.values() if record.status != LoadStatus.OK]
    logger.info("Loaded %d objects, %d sets and %d themes", len(objects), len(sets), len(themes))
    return CatalogView(
        objects=objects,
        sets=sets,
        themes=themes,
        files={file_id(path): path for path in records},
        broken=broken,
        records=records,
        neighbors_of=neighbors_of,
    )
