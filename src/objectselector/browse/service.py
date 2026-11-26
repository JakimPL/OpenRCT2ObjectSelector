import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from objectselector.browse.combining import Combination, Operation, combine
from objectselector.browse.importing import ImportOptions, ImportReport, import_park
from objectselector.browse.injecting import catalog_identity, wanted
from objectselector.browse.states import SelectionState, compute_state
from objectselector.browse.view import CatalogView, ObjectEntry, ThemeEntry
from objectselector.decisions.model import Decision, Selection
from objectselector.decisions.store import DecisionStore
from objectselector.errors import InvalidParkNameError, UnknownObjectError, UnknownParkError
from objectselector.export.injection import InjectionOptions
from objectselector.export.park_export import Injection, InjectionRequest, export_park, inject
from objectselector.formats.park.container import ParkContainer, peek_park
from objectselector.paths import OpenRCT2Layout

FORBIDDEN_NAME_CHARACTERS: Final = frozenset(r'<>:"/\|?*')
PARK_PATTERN: Final = "*.park"
PARK_SUFFIX: Final = ".park"


@dataclass(frozen=True)
class ExportOutcome:
    """Where an export goes and what it does to the park."""

    destination: Path
    injection: Injection


@dataclass(frozen=True)
class ParkFile:
    """A park file the editor can import, named ``folder/file`` so names from different folders never clash."""

    folder: str
    path: Path

    @property
    def identifier(self) -> str:
        return f"{self.folder}/{self.path.name}"


class EditorService:
    """What the editor can ask and do: read the catalog, record decisions and export parks.

    Resolved states are cached per selection and dropped whenever a decision in that selection changes.
    """

    def __init__(self, view: CatalogView, decisions: DecisionStore, openrct2: OpenRCT2Layout) -> None:
        self.view = view
        self.decisions = decisions
        self.openrct2 = openrct2
        self.cached: dict[int, SelectionState] = {}
        self.lock = threading.RLock()
        self.preview_park: tuple[tuple[str, int, float], ParkContainer] | None = None

    def state(self, selection: int) -> SelectionState:
        """The resolved state of a selection; requests arriving together wait and share one computation."""
        with self.lock:
            if selection not in self.cached:
                self.decisions.selection(selection)
                self.cached[selection] = compute_state(
                    self.view, self.decisions.object_decisions(selection), self.decisions.theme_decisions(selection)
                )
            return self.cached[selection]

    def selections(self) -> list[Selection]:
        return self.decisions.selections()

    def object(self, key: str) -> ObjectEntry:
        entry = self.view.object(key)
        if entry is None:
            raise UnknownObjectError(key)
        return entry

    def theme(self, key: str) -> ThemeEntry:
        theme = self.view.themes.get(key)
        if theme is None:
            raise UnknownObjectError(key)
        return theme

    def decide_objects(self, selection: int, changes: dict[str, Decision | None]) -> dict[str, Decision | None]:
        """Writes object decisions and returns the previous ones, so the editor can undo them."""
        for key in changes:
            self.object(key)
        with self.lock:
            previous = self.decisions.set_objects(selection, changes)
            self.cached.pop(selection, None)
        return previous

    def decide_theme(self, selection: int, key: str, decision: Decision | None) -> Decision | None:
        """Changes only the theme's own decision; objects with their own choice keep it. Returns the previous one."""
        self.theme(key)
        with self.lock:
            previous = self.decisions.set_theme(selection, key, decision)
            self.cached.pop(selection, None)
        return previous

    def parks(self) -> list[ParkFile]:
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

    def park(self, identifier: str) -> ParkFile:
        """Finds one of the listed parks by its ``folder/file`` name.

        Raises:
            UnknownParkError: no listed park has that name.
        """
        found = next((item for item in self.parks() if item.identifier == identifier), None)
        if found is None:
            raise UnknownParkError(identifier)
        return found

    def import_selection(self, *, name: str, park: str, options: ImportOptions) -> tuple[Selection, ImportReport]:
        """Creates a new selection from the objects of a landscape, scenario or saved game."""
        imported = import_park(self.view, self.park(park).path.read_bytes(), options)
        created = self.decisions.create_with(name, imported.themes, imported.objects)
        return created, imported.report

    def combination(self, first: int, second: int, operation: Operation) -> Combination:
        return combine(self.view, self.state(first), self.state(second), operation)

    def combination_state(self, combination: Combination) -> SelectionState:
        """How a combination resolves, for previews before anything is saved."""
        return compute_state(self.view, combination.objects, combination.themes)

    def create_combined(self, *, name: str, combination: Combination) -> Selection:
        return self.decisions.create_with(name, combination.themes, combination.objects)

    def duplicate(self, selection: int, name: str) -> Selection:
        return self.decisions.copy(selection, name)

    def destination(self, park: ParkFile, name: str) -> Path:
        """Where a park exported from ``park`` goes: beside it, so a saved game stays a saved game.

        Raises:
            InvalidParkNameError: the name is empty, hidden or holds characters Windows forbids in file names.
        """
        cleaned = name.strip()
        if not cleaned or cleaned.startswith(".") or FORBIDDEN_NAME_CHARACTERS & set(cleaned):
            raise InvalidParkNameError()
        return park.path.with_name(cleaned + PARK_SUFFIX)

    def request(self, selection: int, options: InjectionOptions) -> InjectionRequest:
        return InjectionRequest(
            wanted=wanted(self.view, self.state(selection)), options=options, identify=catalog_identity(self.view)
        )

    def peeked(self, path: Path) -> ParkContainer:
        """Opens a park for previews, remembering the last one so changing options does not read it again."""
        status = path.stat()
        stamp = (str(path), status.st_size, status.st_mtime)
        with self.lock:
            if self.preview_park is None or self.preview_park[0] != stamp:
                self.preview_park = (stamp, peek_park(path.read_bytes()))
            return self.preview_park[1]

    def preview_export(self, selection: int, *, park: str, name: str, options: InjectionOptions) -> ExportOutcome:
        """Works out what an export would do, without writing anything."""
        source = self.park(park)
        destination = self.destination(source, name)
        injection = inject(self.peeked(source.path), self.request(selection, options))
        return ExportOutcome(destination=destination, injection=injection)

    def export(
        self, selection: int, *, park: str, name: str, options: InjectionOptions, overwrite: bool
    ) -> ExportOutcome:
        """Writes a copy of a landscape, scenario or saved game with the selection worked into it."""
        source = self.park(park)
        destination = self.destination(source, name)
        request = self.request(selection, options)
        injection = export_park(source=source.path, destination=destination, request=request, overwrite=overwrite)
        return ExportOutcome(destination=destination, injection=injection)
