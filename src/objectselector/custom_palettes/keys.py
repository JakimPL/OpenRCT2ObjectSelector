from typing import Final

from objectselector.objects.reference import JSON_KEY_PREFIX, JsonReference
from objectselector.objects.types import ObjectType
from objectselector.tokens import is_token

PALETTE_IDENTIFIER_PREFIX: Final = "objectselector.water."
PALETTE_VERSION: Final = "1.0.0"


def palette_identifier(token: str) -> str:
    """The identifier of the water object exported for the palette; it stays the same when the palette is renamed."""
    return f"{PALETTE_IDENTIFIER_PREFIX}{token}"


def palette_reference(token: str) -> JsonReference:
    """How a park refers to the water object exported for the palette."""
    return JsonReference(object_type=ObjectType.WATER, identifier=palette_identifier(token), version=PALETTE_VERSION)


def palette_key(token: str) -> str:
    """The key the editor uses for a palette of yours: the key of the water object a park loads for it."""
    return palette_reference(token).key


def token_of_identifier(identifier: str) -> str | None:
    """The palette token of a water object this program exported, or ``None`` for any other identifier."""
    token = identifier.removeprefix(PALETTE_IDENTIFIER_PREFIX)
    return token if identifier.startswith(PALETTE_IDENTIFIER_PREFIX) and is_token(token) else None


def token_of_key(key: str) -> str | None:
    """The palette token behind an object key, or ``None`` for a key that names no palette made here."""
    return token_of_identifier(key.removeprefix(JSON_KEY_PREFIX)) if key.startswith(JSON_KEY_PREFIX) else None
