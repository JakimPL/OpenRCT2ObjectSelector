import pytest

from objectselector.catalog.record import NO_TRAITS, FileFormat, FileStamp, LoadStatus, ObjectRecord, SourceKind
from objectselector.formats.dat.descriptor import LegacyDescriptor
from objectselector.objects.reference import JsonReference, LegacyReference
from objectselector.objects.types import ObjectType
from objectselector.similarity.fingerprints import Fingerprint
from objectselector.similarity.grouping import build_groups


def legacy_record(path: str, name: str, *, checksum: int, status: LoadStatus = LoadStatus.OK) -> ObjectRecord:
    return ObjectRecord(
        stamp=FileStamp(path=path, size=1, modified=0.0),
        source=SourceKind.CUSTOM,
        file_format=FileFormat.DAT,
        status=status,
        problem=None,
        object_type=ObjectType.SMALL_SCENERY,
        reference=LegacyReference(descriptor=LegacyDescriptor(flags=1, name=name.ljust(8), checksum=checksum)),
        name=name,
        authors=(),
        scenery_group=None,
        group_members=(),
        exported_theme=None,
        legacy_identifier=name,
        image_count=4,
        traits=NO_TRAITS,
        details=None,
        views=(),
        parts=(),
    )


def json_record(path: str, identifier: str, original: str | None) -> ObjectRecord:
    return legacy_record(path, "unused", checksum=0).model_copy(
        update={
            "file_format": FileFormat.PARKOBJ,
            "reference": JsonReference(object_type=ObjectType.SMALL_SCENERY, identifier=identifier, version="1.0.0"),
            "legacy_identifier": original,
        }
    )


def print_of(exact: str, shade: str) -> Fingerprint:
    return Fingerprint(exact=exact, shade=shade, perceptual="0" * 32, aspect=1.0)


@pytest.fixture
def records() -> dict[str, ObjectRecord]:
    items = [
        legacy_record("pack/TREE1.DAT", "TREE1", checksum=1),
        legacy_record("TREE1.DAT", "TREE1", checksum=1),
        json_record("tree1.parkobj", "a.scenery_small.tree1", "TREE1"),
        legacy_record("TREE2.DAT", "TREE2", checksum=2),
        legacy_record("COPY.DAT", "COPY", checksum=3),
        legacy_record("ROCK1.DAT", "ROCK1", checksum=4),
        legacy_record("BROKEN.DAT", "BROKEN", checksum=5, status=LoadStatus.BROKEN),
    ]
    return {item.path: item for item in items}


@pytest.fixture
def fingerprints() -> dict[str, Fingerprint]:
    return {
        "TREE2.DAT": print_of("e2", "green-tree"),
        "COPY.DAT": print_of("e2", "green-tree"),
        "TREE1.DAT": print_of("e1", "green-tree"),
        "ROCK1.DAT": print_of("e3", "rock"),
    }


def test_identity_and_conversions_are_duplicates(
    records: dict[str, ObjectRecord], fingerprints: dict[str, Fingerprint]
) -> None:
    groups = build_groups(records, fingerprints)
    assert {groups[path].duplicate for path in ("pack/TREE1.DAT", "TREE1.DAT", "tree1.parkobj")} == {"tree1.parkobj"}


def test_identical_pixels_are_duplicates(
    records: dict[str, ObjectRecord], fingerprints: dict[str, Fingerprint]
) -> None:
    groups = build_groups(records, fingerprints)
    assert groups["COPY.DAT"].duplicate == groups["TREE2.DAT"].duplicate == "COPY.DAT"


def test_shared_shading_makes_variants(records: dict[str, ObjectRecord], fingerprints: dict[str, Fingerprint]) -> None:
    groups = build_groups(records, fingerprints)
    assert groups["TREE2.DAT"].variant == groups["pack/TREE1.DAT"].variant
    assert groups["ROCK1.DAT"].variant == "ROCK1.DAT"


def test_series_share_a_family_and_broken_files_are_left_out(
    records: dict[str, ObjectRecord], fingerprints: dict[str, Fingerprint]
) -> None:
    groups = build_groups(records, fingerprints)
    assert groups["TREE2.DAT"].family is not None
    assert groups["TREE2.DAT"].family == groups["TREE1.DAT"].family
    assert groups["ROCK1.DAT"].family is None
    assert "BROKEN.DAT" not in groups
