from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector.formats.dat.descriptor import NAME_LENGTH
from objectselector.objects.reference import JsonReference, LegacyReference, ObjectReference

DAT_ENTRY_PREFIX: Final = "$DAT:"
DAT_ENTRY_SEPARATOR: Final = "|"
FLAGS_BASE: Final = 16


class LegacyEntry(BaseModel):
    """A DAT object a JSON scenery group lists by its descriptor flags and eight-character name."""

    model_config = ConfigDict(frozen=True)

    flags: int
    name: str


class NamedEntry(BaseModel):
    """An object a scenery group lists by a bare name: a JSON identifier, or a DAT name in a DAT group."""

    model_config = ConfigDict(frozen=True)

    name: str


type GroupEntry = LegacyEntry | NamedEntry


def parse_group_entry(text: str) -> GroupEntry:
    """Reads one ``entries`` item of a scenery group.

    JSON groups list DAT objects as ``$DAT:<flags in hex>|<name padded to eight characters>``. Any other text,
    including a ``$DAT:`` entry that doesn't follow that form, is a bare name.
    """
    if not text.startswith(DAT_ENTRY_PREFIX):
        return NamedEntry(name=text)
    flags, separator, name = text[len(DAT_ENTRY_PREFIX) :].partition(DAT_ENTRY_SEPARATOR)
    try:
        number = int(flags, FLAGS_BASE)
    except ValueError:
        return NamedEntry(name=text)
    if not separator:
        return NamedEntry(name=text)
    return LegacyEntry(flags=number, name=name.rstrip(" "))


def group_entry(reference: ObjectReference) -> str:
    """How a JSON scenery group lists the object: a JSON object by identifier, a DAT object in ``$DAT:`` form."""
    match reference:
        case JsonReference(identifier=identifier):
            return identifier
        case LegacyReference(descriptor=descriptor):
            name = descriptor.name.ljust(NAME_LENGTH)[:NAME_LENGTH]
            return f"{DAT_ENTRY_PREFIX}{descriptor.flags:08X}{DAT_ENTRY_SEPARATOR}{name}"
