import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Final

PARK_OBJECT_SUFFIX: Final = ".parkobj"
PARTIAL_SUFFIX: Final = ".partial"


@dataclass(frozen=True)
class GeneratedFile:
    """An object file made in the editor, such as a theme's tab or a palette, with the name the user knows it by."""

    name: str
    path: Path
    contents: bytes

    @property
    def is_current(self) -> bool:
        return self.path.is_file() and self.path.read_bytes() == self.contents


class GeneratedWriter:
    """Installs the objects made in the editor into OpenRCT2's object folder.

    A file is rewritten only when its contents change, as a whole, by replacing the old file in one step, so the game
    never reads half a file. Installs run one at a time, as several pages may export at once.
    """

    def __init__(self) -> None:
        self.lock = threading.Lock()

    @staticmethod
    def pending(files: list[GeneratedFile]) -> list[str]:
        """Names of the files an install would write."""
        return [file.name for file in files if not file.is_current]

    def write(self, files: list[GeneratedFile]) -> list[str]:
        """Writes the files that are missing or out of date; returns their names."""
        with self.lock:
            written = [file for file in files if not file.is_current]
            for file in written:
                file.path.parent.mkdir(parents=True, exist_ok=True)
                partial = file.path.with_name(file.path.name + PARTIAL_SUFFIX)
                partial.write_bytes(file.contents)
                partial.replace(file.path)
        return [file.name for file in written]
