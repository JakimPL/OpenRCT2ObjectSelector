import re
import uuid
from typing import Final

from objectselector.objects.reference import JsonReference
from objectselector.objects.types import ObjectType

CUSTOM_PREFIX: Final = "custom:"
GROUP_IDENTIFIER_PREFIX: Final = "objectselector.scenery_group."
TOKEN_PATTERN: Final = re.compile(r"[0-9a-f]{32}")
GROUP_VERSION: Final = "1.0.0"


def new_token() -> str:
    """A random UUID in hex: unique across machines, so a theme shared as a file still matches its owner's copy."""
    return uuid.uuid4().hex


def is_token(text: str) -> bool:
    return TOKEN_PATTERN.fullmatch(text) is not None


def custom_key(token: str) -> str:
    """The key the editor uses for a theme of yours, apart from the ``json:`` and ``dat:`` keys of objects."""
    return f"{CUSTOM_PREFIX}{token}"


def token_of(key: str) -> str | None:
    """The theme's token, or ``None`` for a key that names no theme of yours."""
    token = key.removeprefix(CUSTOM_PREFIX)
    return token if key.startswith(CUSTOM_PREFIX) and is_token(token) else None


def group_identifier(token: str) -> str:
    """The identifier of the scenery group exported for the theme; it stays the same when the theme is renamed."""
    return f"{GROUP_IDENTIFIER_PREFIX}{token}"


def group_reference(token: str) -> JsonReference:
    """How a park refers to the scenery group exported for the theme."""
    return JsonReference(
        object_type=ObjectType.SCENERY_GROUP, identifier=group_identifier(token), version=GROUP_VERSION
    )


def token_of_identifier(identifier: str) -> str | None:
    """The theme token of a scenery group this program exported, or ``None`` for any other identifier."""
    token = identifier.removeprefix(GROUP_IDENTIFIER_PREFIX)
    return token if identifier.startswith(GROUP_IDENTIFIER_PREFIX) and is_token(token) else None
