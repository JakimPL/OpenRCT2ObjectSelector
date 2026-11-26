import threading
from datetime import UTC, datetime
from pathlib import Path

from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.library.model import Removal, RemovedFile
from objectselector.library.quarantine import quarantine
from objectselector.library.store import LibraryStore
from objectselector.paths import OpenRCT2Layout


class LibraryRemovals:
    """Takes objects out of the library: their files go to the quarantine folder and each removal is recorded.

    Callers hold ``lock`` from planning a removal until the view leaves the objects out.
    """

    def __init__(self, openrct2: OpenRCT2Layout, library: LibraryStore) -> None:
        self.openrct2 = openrct2
        self.library = library
        self.lock = threading.Lock()

    @property
    def quarantine_directory(self) -> Path:
        return self.openrct2.quarantine_directory

    def take_out(self, view: CatalogView, entries: list[ObjectEntry]) -> list[Removal]:
        """Moves every file of the entries into quarantine, all or none, and records where each one went."""
        moved = quarantine(
            [Path(path) for entry in entries for path in entry.files],
            object_directory=self.openrct2.object_directory,
            quarantine_directory=self.quarantine_directory,
        )
        removed_at = datetime.now(UTC)
        removals = [
            Removal(
                key=entry.key,
                name=entry.name,
                object_type=entry.object_type,
                removed_at=removed_at,
                files=tuple(
                    RemovedFile(path=path, quarantined=str(moved[Path(path)]), identity=identity(view, path))
                    for path in entry.files
                ),
            )
            for entry in entries
        ]
        self.library.record(removals)
        return removals


def identity(view: CatalogView, path: str) -> str | None:
    """The park key a file carries, or ``None`` for a file the selector could not read."""
    reference = view.records[path].reference
    return None if reference is None else reference.key
