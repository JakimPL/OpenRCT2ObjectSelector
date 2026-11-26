import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from objectselector.errors import InvalidParkNameError, UnknownParkError
from objectselector.formats.park.container import ParkContainer, peek_park
from objectselector.paths import PARK_SUFFIX, OpenRCT2Layout

FORBIDDEN_NAME_CHARACTERS: Final = frozenset(r'<>:"/\|?*')
PARK_PATTERN: Final = "*" + PARK_SUFFIX


@dataclass(frozen=True)
class ParkFile:
    """A park file the editor can import, named ``folder/file`` so names from different folders never clash."""

    folder: str
    path: Path

    @property
    def identifier(self) -> str:
        return f"{self.folder}/{self.path.name}"


class ParkFiles:
    """The landscapes, scenarios and saved games in the OpenRCT2 user folders, for importing and exporting."""

    def __init__(self, openrct2: OpenRCT2Layout) -> None:
        self.openrct2 = openrct2
        self.lock = threading.Lock()
        self.preview: tuple[tuple[str, int, float], ParkContainer] | None = None

    def listing(self) -> list[ParkFile]:
        folders = {
            "landscape": self.openrct2.landscape_directory,
            "save": self.openrct2.save_directory,
            "scenario": self.openrct2.scenario_directory,
        }
        return [
            ParkFile(folder=folder, path=path)
            for folder, directory in folders.items()
            if directory.is_dir()
            for path in sorted(directory.glob(PARK_PATTERN))
        ]

    def find(self, identifier: str) -> ParkFile:
        """Finds one of the listed parks by its ``folder/file`` name.

        Raises:
            UnknownParkError: no listed park has that name.
        """
        found = next((item for item in self.listing() if item.identifier == identifier), None)
        if found is None:
            raise UnknownParkError(identifier)
        return found

    def destination(self, park: ParkFile, name: str) -> Path:
        """Where a park exported from ``park`` goes: beside it, so a saved game stays a saved game.

        Raises:
            InvalidParkNameError: the name is empty, hidden or holds characters Windows forbids in file names.
        """
        cleaned = name.strip()
        if not cleaned or cleaned.startswith(".") or FORBIDDEN_NAME_CHARACTERS & set(cleaned):
            raise InvalidParkNameError()
        return park.path.with_name(cleaned + PARK_SUFFIX)

    def peeked(self, path: Path) -> ParkContainer:
        """Opens a park for previews, remembering the last one so changing options reuses it."""
        status = path.stat()
        stamp = (str(path), status.st_size, status.st_mtime)
        with self.lock:
            if self.preview is None or self.preview[0] != stamp:
                self.preview = (stamp, peek_park(path.read_bytes()))
            return self.preview[1]
