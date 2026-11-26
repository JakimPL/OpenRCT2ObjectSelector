from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector.errors import UnknownObjectTypeError
from objectselector.formats.binary import ByteReader
from objectselector.objects.types import LEGACY_ORDER, ObjectType

DESCRIPTOR_SIZE: Final = 16
NAME_LENGTH: Final = 8
TYPE_MASK: Final = 0x0F
SOURCE_GAME_SHIFT: Final = 4
SOURCE_GAME_MASK: Final = 0x0F
NAME_ENCODING: Final = "latin-1"
EMPTY_FLAGS: Final = 0xFFFFFFFF
WACKY_WORLDS: Final = 1
TIME_TWISTER: Final = 2
ROLLERCOASTER_TYCOON_2: Final = 8
ORIGINAL_GAMES: Final = frozenset({WACKY_WORLDS, TIME_TWISTER, ROLLERCOASTER_TYCOON_2})


class LegacyDescriptor(BaseModel):
    """The 16-byte header that names a DAT object: flags, an eight-character name and a checksum.

    OpenRCT2 and park files refer to legacy objects by this triple.
    """

    model_config = ConfigDict(frozen=True)

    flags: int
    name: str
    checksum: int

    @property
    def type_code(self) -> int:
        return self.flags & TYPE_MASK

    @property
    def object_type(self) -> ObjectType:
        if self.type_code >= len(LEGACY_ORDER):
            raise UnknownObjectTypeError(self.type_code)
        return LEGACY_ORDER[self.type_code]

    @property
    def source_game(self) -> int:
        return (self.flags >> SOURCE_GAME_SHIFT) & SOURCE_GAME_MASK

    @property
    def from_original_game(self) -> bool:
        """Whether the object shipped with RollerCoaster Tycoon 2 or one of its expansion packs."""
        return self.source_game in ORIGINAL_GAMES

    @property
    def is_empty(self) -> bool:
        return self.flags == EMPTY_FLAGS

    @property
    def identifier(self) -> str:
        """The name with its space padding removed, which is how OpenRCT2 shows legacy identifiers."""
        return self.name.rstrip(" ")

    def to_bytes(self) -> bytes:
        padded = self.name.ljust(NAME_LENGTH)[:NAME_LENGTH].encode(NAME_ENCODING)
        return self.flags.to_bytes(4, "little") + padded + self.checksum.to_bytes(4, "little")


def read_descriptor(reader: ByteReader) -> LegacyDescriptor:
    flags = reader.read_uint32()
    name = reader.read_bytes(NAME_LENGTH).decode(NAME_ENCODING)
    checksum = reader.read_uint32()
    return LegacyDescriptor(flags=flags, name=name, checksum=checksum)
