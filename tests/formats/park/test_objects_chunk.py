import pytest

from objectselector.errors import ParkFormatError
from objectselector.formats.park.objects_chunk import ObjectList, read_object_list, write_object_list
from objectselector.objects.types import ObjectType


def test_round_trip_keeps_slots_and_holes(object_list: ObjectList) -> None:
    data = write_object_list(object_list)
    assert read_object_list(data) == object_list
    assert data[:4] == (4).to_bytes(4, "little")


def test_references_skip_empty_slots(object_list: ObjectList) -> None:
    assert len(object_list.references(ObjectType.FOOTPATH_SURFACE)) == 1
    assert object_list.references(ObjectType.CLIMATE) == ()
    assert "json:rct1.footpath_surface.tarmac" in object_list.keys()


def test_unknown_descriptor_kind_raises() -> None:
    data = b"".join(value.to_bytes(4, "little") for value in (1, 0, 1, 7))
    with pytest.raises(ParkFormatError):
        read_object_list(data)
