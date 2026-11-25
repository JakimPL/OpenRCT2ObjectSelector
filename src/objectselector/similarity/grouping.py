from collections import defaultdict
from collections.abc import Callable, Iterable
from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector.catalog.record import FileFormat, LoadStatus, ObjectRecord, SourceKind
from objectselector.similarity.fingerprints import Fingerprint
from objectselector.similarity.names import family_key
from objectselector.similarity.union_find import UnionFind

FORMAT_PREFERENCE: Final[dict[FileFormat, int]] = {FileFormat.JSON: 0, FileFormat.PARKOBJ: 0, FileFormat.DAT: 1}


class ObjectGroups(BaseModel):
    """The groups one object belongs to, each named after its preferred member's path."""

    model_config = ConfigDict(frozen=True)

    duplicate: str
    variant: str
    family: str | None


def preference(record: ObjectRecord) -> tuple[int, int, int, int, int, str]:
    """Orders copies from most to least preferable: readable, built in, JSON, complete, near the top folder."""
    return (
        record.status != LoadStatus.OK,
        record.source != SourceKind.BUILT_IN,
        FORMAT_PREFERENCE[record.file_format],
        -record.image_count,
        record.path.count("\\") + record.path.count("/"),
        record.path,
    )


def union_by(union_find: UnionFind, paths: Iterable[str], key: Callable[[str], str | None]) -> None:
    buckets: dict[str, list[str]] = defaultdict(list)
    for path in paths:
        value = key(path)
        if value is not None:
            buckets[value].append(path)
    for members in buckets.values():
        union_find.union_all(members)


def legacy_identity(record: ObjectRecord) -> str | None:
    """Joins DAT files with the same name and type, and JSON objects converted from them."""
    if record.legacy_identifier is None or record.object_type is None:
        return None
    return f"{record.object_type.value}:{record.legacy_identifier.upper()}"


def representatives(union_find: UnionFind, records: dict[str, ObjectRecord]) -> dict[str, str]:
    """Maps each path to the preferred member of its set."""
    chosen: dict[str, str] = {}
    for members in union_find.groups():
        best = min(members, key=lambda path: preference(records[path]))
        for member in members:
            chosen[member] = best
    return chosen


def build_groups(records: dict[str, ObjectRecord], fingerprints: dict[str, Fingerprint]) -> dict[str, ObjectGroups]:
    """Groups readable objects into duplicates, color variants and name-based families."""
    paths = [path for path, record in records.items() if record.status == LoadStatus.OK]
    duplicates = UnionFind(paths)
    union_by(duplicates, paths, lambda path: record_key(records[path]))
    union_by(duplicates, paths, lambda path: legacy_identity(records[path]))
    union_by(duplicates, paths, lambda path: fingerprint_value(fingerprints, path, exact=True))
    variants = UnionFind(paths)
    for members in duplicates.groups():
        variants.union_all(members)
    union_by(variants, paths, lambda path: fingerprint_value(fingerprints, path, exact=False))
    families = UnionFind(paths)
    union_by(families, paths, lambda path: family_key(records[path]))
    duplicate_of = representatives(duplicates, records)
    variant_of = representatives(variants, records)
    family_of = representatives(families, records)
    family_sizes = count_members(family_of)
    return {
        path: ObjectGroups(
            duplicate=duplicate_of[path],
            variant=variant_of[path],
            family=family_of[path] if family_sizes[family_of[path]] > 1 else None,
        )
        for path in paths
    }


def record_key(record: ObjectRecord) -> str | None:
    return record.reference.key if record.reference is not None else None


def fingerprint_value(fingerprints: dict[str, Fingerprint], path: str, *, exact: bool) -> str | None:
    found = fingerprints.get(path)
    if found is None:
        return None
    return found.exact if exact else found.shade


def count_members(assignment: dict[str, str]) -> dict[str, int]:
    sizes: dict[str, int] = defaultdict(int)
    for group in assignment.values():
        sizes[group] += 1
    return sizes
