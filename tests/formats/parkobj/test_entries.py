from dataclasses import dataclass

import pytest

from objectselector.formats.dat.descriptor import LegacyDescriptor
from objectselector.formats.parkobj.entries import GroupEntry, LegacyEntry, NamedEntry, group_entry, parse_group_entry
from objectselector.objects.reference import JsonReference, LegacyReference, ObjectReference
from objectselector.objects.types import ObjectType


@dataclass(frozen=True)
class EntryCase:
    text: str
    expected: GroupEntry


@pytest.mark.parametrize(
    "case",
    [
        EntryCase(text="rct2.scenery_small.tbp", expected=NamedEntry(name="rct2.scenery_small.tbp")),
        EntryCase(text="TREE1", expected=NamedEntry(name="TREE1")),
        EntryCase(text="$DAT:09F55701|TSGCC   ", expected=LegacyEntry(flags=0x09F55701, name="TSGCC")),
        EntryCase(text="$DAT:00000001|LONGNAME", expected=LegacyEntry(flags=1, name="LONGNAME")),
        EntryCase(text="$DAT:nothex|TSGCC", expected=NamedEntry(name="$DAT:nothex|TSGCC")),
        EntryCase(text="$DAT:09F55701", expected=NamedEntry(name="$DAT:09F55701")),
    ],
)
def test_parse_group_entry(case: EntryCase) -> None:
    assert parse_group_entry(case.text) == case.expected


@dataclass(frozen=True)
class WrittenCase:
    reference: ObjectReference
    expected: str


@pytest.mark.parametrize(
    "case",
    [
        WrittenCase(
            reference=JsonReference(object_type=ObjectType.SMALL_SCENERY, identifier="a.b.bench", version="1.0.0"),
            expected="a.b.bench",
        ),
        WrittenCase(
            reference=LegacyReference(descriptor=LegacyDescriptor(flags=0x09F55701, name="TSGCC   ", checksum=7)),
            expected="$DAT:09F55701|TSGCC   ",
        ),
        WrittenCase(
            reference=LegacyReference(descriptor=LegacyDescriptor(flags=1, name="ROCK", checksum=7)),
            expected="$DAT:00000001|ROCK    ",
        ),
    ],
)
def test_group_entry_writes_the_form_groups_use(case: WrittenCase) -> None:
    assert group_entry(case.reference) == case.expected


def test_written_dat_entries_read_back() -> None:
    reference = LegacyReference(descriptor=LegacyDescriptor(flags=0x09F55701, name="TSGCC   ", checksum=7))
    assert parse_group_entry(group_entry(reference)) == LegacyEntry(flags=0x09F55701, name="TSGCC")
