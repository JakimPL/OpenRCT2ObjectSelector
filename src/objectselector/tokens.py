import re
import uuid
from typing import Final

TOKEN_PATTERN: Final = re.compile(r"[0-9a-f]{32}")


def new_token() -> str:
    """A random UUID in hex: unique across machines, so a file shared by its maker still matches the maker's copy."""
    return uuid.uuid4().hex


def is_token(text: str) -> bool:
    return TOKEN_PATTERN.fullmatch(text) is not None
