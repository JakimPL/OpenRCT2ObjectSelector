from enum import StrEnum
from typing import Final, Protocol

from pydantic import BaseModel, ConfigDict


class ChangeKind(StrEnum):
    OBJECTS = "objects"
    THEMES = "themes"
    SELECTIONS = "selections"
    EXPORT_SETTINGS = "export_settings"
    LIBRARY = "library"


LIBRARY_SELECTION: Final = 0


class Change(BaseModel):
    """A saved edit, described for everyone who has the editor open.

    ``keys`` names the objects or themes that changed; a change to the list of selections carries none.
    A library change concerns every selection and carries ``LIBRARY_SELECTION``, which names none of them.
    ``origin`` identifies the editor page that made the change, so that page can recognize its own edits.
    """

    model_config = ConfigDict(frozen=True)

    kind: ChangeKind
    selection: int
    keys: tuple[str, ...]
    origin: str


class ChangeListener(Protocol):
    """Hears about every saved edit, right after it is written."""

    def changed(self, change: Change) -> None: ...
