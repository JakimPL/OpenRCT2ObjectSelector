from enum import IntEnum
from typing import Final

from objectselector.formats.binary import ByteReader

END_OF_TABLE: Final = 0xFF
STRING_ENCODING: Final = "cp1252"


class LegacyLanguage(IntEnum):
    """Language numbers used in RCT2 string tables."""

    ENGLISH_UK = 0
    ENGLISH_US = 1
    FRENCH = 2
    GERMAN = 3
    SPANISH = 4
    ITALIAN = 5
    DUTCH = 6
    SWEDISH = 7
    JAPANESE = 8
    KOREAN = 9
    CHINESE_SIMPLIFIED = 10
    CHINESE_TRADITIONAL = 11
    UNDEFINED = 12
    PORTUGUESE = 13


PREFERRED_LANGUAGES: Final = (LegacyLanguage.ENGLISH_US, LegacyLanguage.ENGLISH_UK)

type StringTable = dict[int, str]


def read_string_table(reader: ByteReader) -> StringTable:
    """Reads (language, text) pairs until the end marker, keeping the non-blank entries."""
    table: StringTable = {}
    while (language := reader.read_uint8()) != END_OF_TABLE:
        text = reader.read_null_terminated().decode(STRING_ENCODING, errors="replace").strip()
        if text:
            table[language] = text
    return table


def preferred_text(table: StringTable) -> str | None:
    """Picks American English, then British English, then the first language present."""
    for language in PREFERRED_LANGUAGES:
        if language in table:
            return table[language]
    return next(iter(table.values()), None)
