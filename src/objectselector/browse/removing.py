import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.errors import NotRemovableError
from objectselector.library.model import Removal, RemovalScope, RemovedFile
from objectselector.library.quarantine import quarantine
from objectselector.library.store import LibraryStore
from objectselector.paths import OpenRCT2Layout


@dataclass(frozen=True)
class RemovalPlan:
    """What a removal takes out of the library, and how many of the objects it names stay because they ship with
    OpenRCT2, so the confirmation can say both."""

    entries: tuple[ObjectEntry, ...]
    staying: int


@dataclass(frozen=True)
class RemovalOutcome:
    """The objects a removal took out of the library, and how many of the named objects stayed."""

    removals: list[Removal]
    staying: int


def plan_removal(view: CatalogView, keys: list[str], scope: RemovalScope) -> RemovalPlan:
    """The objects that removing ``keys`` within ``scope`` takes out, each once, in the order the keys name them.

    Raises:
        UnknownObjectError: the view holds no such object, or no such theme for a theme scope.
        NotRemovableError: nothing within ``scope`` can be removed.
    """
    names = [view.object(key).name for key in keys]
    candidates = list(dict.fromkeys(candidate for key in keys for candidate in scoped(view, key, scope)))
    removable = tuple(view.objects[candidate] for candidate in candidates if view.removable(candidate))
    if not removable:
        raise NotRemovableError(tuple(names))
    return RemovalPlan(entries=removable, staying=len(candidates) - len(removable))


def scoped(view: CatalogView, key: str, scope: RemovalScope) -> list[str]:
    """The objects one card stands for within ``scope``."""
    match scope:
        case RemovalScope.OBJECT:
            return [key]
        case RemovalScope.COLOR_SET:
            return view.color_set(key)
        case RemovalScope.THEME_AND_OBJECTS:
            return [key, *view.theme(key).members]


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

    def take_out(self, view: CatalogView, entries: tuple[ObjectEntry, ...]) -> list[Removal]:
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
