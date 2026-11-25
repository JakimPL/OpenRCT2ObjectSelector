import re
from typing import Final

from objectselector.catalog.record import ObjectRecord
from objectselector.objects.reference import JsonReference, LegacyReference

LEGACY_TRAILING_NUMBER: Final = re.compile(r"[\W_]*\d+[A-Za-z]?$")
JSON_SUFFIX_TOKEN: Final = re.compile(r"^(\d+|[a-z]{1,3}\d*)$", re.IGNORECASE)
JSON_SEPARATOR: Final = "."
TOKEN_SEPARATOR: Final = "_"
MINIMUM_STEM_LENGTH: Final = 3
JSON_ID_PARTS: Final = 3


def legacy_stem(name: str) -> str | None:
    """``DEPCST10`` and ``1J-ASQ2`` become ``DEPCST`` and ``1J-ASQ``: the shared part of a numbered series."""
    stem = LEGACY_TRAILING_NUMBER.sub("", name.strip())
    return stem.upper() if len(stem) >= MINIMUM_STEM_LENGTH and stem != name.strip() else None


def json_stem(identifier: str) -> str | None:
    """``author.scenery_small.table_a_hd`` becomes ``author:table``: the author and the first meaningful words."""
    parts = identifier.split(JSON_SEPARATOR)
    if len(parts) < JSON_ID_PARTS:
        return None
    author, name = parts[0], JSON_SEPARATOR.join(parts[2:])
    tokens = name.split(TOKEN_SEPARATOR)
    while len(tokens) > 1 and JSON_SUFFIX_TOKEN.match(tokens[-1]):
        tokens.pop()
    base = LEGACY_TRAILING_NUMBER.sub("", TOKEN_SEPARATOR.join(tokens))
    if len(base) < MINIMUM_STEM_LENGTH:
        return None
    return f"{author.lower()}:{base.lower()}"


def family_key(record: ObjectRecord) -> str | None:
    """A name-based key that puts the members of one numbered or lettered series together."""
    match record.reference:
        case LegacyReference():
            return legacy_stem(record.reference.descriptor.identifier)
        case JsonReference():
            return json_stem(record.reference.identifier)
        case None:
            return None
