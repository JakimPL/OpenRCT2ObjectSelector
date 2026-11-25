from dataclasses import dataclass
from enum import IntEnum
from typing import Final

from objectselector import messages
from objectselector.errors import ParkFormatError
from objectselector.formats.binary import ByteReader
from objectselector.formats.dat.descriptor import read_descriptor
from objectselector.objects.reference import JsonReference, LegacyReference, ObjectReference
from objectselector.objects.types import PARK_ORDER, ObjectType

TEXT_ENCODING: Final = "utf-8"
NULL_BYTE: Final = b"\x00"


class DescriptorKind(IntEnum):
    NONE = 0
    DAT = 1
    JSON = 2


type ObjectSlot = ObjectReference | None


@dataclass(frozen=True)
class ObjectList:
    """The objects a park loads, per type, in slot order; empty slots stay so indices used by the map keep working."""

    lists: dict[ObjectType, tuple[ObjectSlot, ...]]

    def references(self, object_type: ObjectType) -> tuple[ObjectReference, ...]:
        return tuple(slot for slot in self.lists.get(object_type, ()) if slot is not None)

    def keys(self) -> set[str]:
        return {slot.key for slots in self.lists.values() for slot in slots if slot is not None}


def read_text(reader: ByteReader) -> str:
    return reader.read_null_terminated().decode(TEXT_ENCODING)


def read_slot(reader: ByteReader, object_type: ObjectType) -> ObjectSlot:
    kind = reader.read_uint32()
    match kind:
        case DescriptorKind.NONE:
            return None
        case DescriptorKind.DAT:
            return LegacyReference(descriptor=read_descriptor(reader))
        case DescriptorKind.JSON:
            identifier = read_text(reader)
            return JsonReference(object_type=object_type, identifier=identifier, version=read_text(reader))
        case _:
            raise ParkFormatError(messages.UNKNOWN_DESCRIPTOR_KIND.format(kind=kind))


def read_object_list(data: bytes) -> ObjectList:
    """Reads the OBJECTS chunk, where every integer is stored as 32 bits."""
    reader = ByteReader(data)
    lists: dict[ObjectType, tuple[ObjectSlot, ...]] = {}
    for _ in range(reader.read_uint32()):
        object_type = PARK_ORDER[reader.read_uint32()]
        count = reader.read_uint32()
        lists[object_type] = tuple(read_slot(reader, object_type) for _ in range(count))
    return ObjectList(lists=lists)


def encode_uint32(value: int) -> bytes:
    return value.to_bytes(4, "little")


def encode_text(text: str) -> bytes:
    return text.encode(TEXT_ENCODING) + NULL_BYTE


def encode_slot(slot: ObjectSlot) -> bytes:
    match slot:
        case None:
            return encode_uint32(DescriptorKind.NONE)
        case LegacyReference():
            return encode_uint32(DescriptorKind.DAT) + slot.descriptor.to_bytes()
        case JsonReference():
            return encode_uint32(DescriptorKind.JSON) + encode_text(slot.identifier) + encode_text(slot.version)


def write_object_list(object_list: ObjectList) -> bytes:
    parts = [encode_uint32(len(object_list.lists))]
    for object_type, slots in object_list.lists.items():
        parts.append(encode_uint32(object_type.park_index) + encode_uint32(len(slots)))
        parts.extend(encode_slot(slot) for slot in slots)
    return b"".join(parts)
