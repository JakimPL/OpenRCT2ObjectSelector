import threading
from dataclasses import dataclass
from pathlib import Path

from objectselector.browse.changes import Change, ChangeKind, ChangeListener
from objectselector.browse.combining import Combination, Operation, combine
from objectselector.browse.importing import ImportOptions, ImportReport, import_park
from objectselector.browse.injecting import catalog_identity, wanted
from objectselector.browse.parks import ParkFiles
from objectselector.browse.states import SelectionState, compute_state
from objectselector.browse.view import CatalogView, ObjectEntry, ThemeEntry
from objectselector.decisions.model import Decision, RestoreOutcome, Reversal, Selection
from objectselector.decisions.store import DecisionStore
from objectselector.errors import UnknownObjectError
from objectselector.export.injection import InjectionOptions
from objectselector.export.park_export import Injection, InjectionRequest, export_park, inject
from objectselector.paths import OpenRCT2Layout


@dataclass(frozen=True)
class ExportOutcome:
    """Where an export goes and what it does to the park."""

    destination: Path
    injection: Injection


class EditorService:
    """What the editor can ask and do: read the catalog, record decisions and export parks.

    Resolved states are cached per selection and dropped whenever a decision in that selection changes.
    Every write is reported to the listener once it is saved, naming the editor page that made it.
    """

    def __init__(
        self, view: CatalogView, decisions: DecisionStore, openrct2: OpenRCT2Layout, listener: ChangeListener
    ) -> None:
        self.view = view
        self.decisions = decisions
        self.parks = ParkFiles(openrct2)
        self.listener = listener
        self.cached: dict[int, SelectionState] = {}
        self.lock = threading.RLock()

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

    def announce(self, kind: ChangeKind, selection: int, keys: tuple[str, ...], *, origin: str) -> None:
        self.listener.changed(Change(kind=kind, selection=selection, keys=keys, origin=origin))

    def create(self, name: str, *, origin: str) -> Selection:
        created = self.decisions.create(name)
        self.announce(ChangeKind.SELECTIONS, created.identifier, (), origin=origin)
        return created

    def rename(self, selection: int, name: str, *, origin: str) -> Selection:
        renamed = self.decisions.rename(selection, name)
        self.announce(ChangeKind.SELECTIONS, selection, (), origin=origin)
        return renamed

    def delete(self, selection: int, *, origin: str) -> None:
        with self.lock:
            self.decisions.delete(selection)
            self.cached.pop(selection, None)
        self.announce(ChangeKind.SELECTIONS, selection, (), origin=origin)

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

    def decide_objects(
        self, selection: int, changes: dict[str, Decision | None], *, origin: str
    ) -> dict[str, Decision | None]:
        """Writes object decisions and returns the previous ones, so the editor can undo them."""
        for key in changes:
            self.object(key)
        with self.lock:
            previous = self.decisions.set_objects(selection, changes)
            self.cached.pop(selection, None)
        self.announce(ChangeKind.OBJECTS, selection, tuple(changes), origin=origin)
        return previous

    def decide_theme(self, selection: int, key: str, decision: Decision | None, *, origin: str) -> Decision | None:
        """Changes only the theme's own decision; objects with their own choice keep it. Returns the previous one."""
        self.theme(key)
        with self.lock:
            previous = self.decisions.set_theme(selection, key, decision)
            self.cached.pop(selection, None)
        self.announce(ChangeKind.THEMES, selection, (key,), origin=origin)
        return previous

    def restore_objects(self, selection: int, reversals: dict[str, Reversal], *, origin: str) -> RestoreOutcome:
        """Undoes object decisions, keeping the ones someone changed again since."""
        for key in reversals:
            self.object(key)
        with self.lock:
            outcome = self.decisions.restore_objects(selection, reversals)
            self.cached.pop(selection, None)
        if outcome.restored:
            self.announce(ChangeKind.OBJECTS, selection, outcome.restored, origin=origin)
        return outcome

    def restore_theme(self, selection: int, key: str, reversal: Reversal, *, origin: str) -> RestoreOutcome:
        """Undoes a theme decision unless someone changed it again since."""
        self.theme(key)
        with self.lock:
            outcome = self.decisions.restore_theme(selection, key, reversal)
            self.cached.pop(selection, None)
        if outcome.restored:
            self.announce(ChangeKind.THEMES, selection, outcome.restored, origin=origin)
        return outcome

    def import_selection(
        self, *, name: str, park: str, options: ImportOptions, origin: str
    ) -> tuple[Selection, ImportReport]:
        """Creates a new selection from the objects of a landscape, scenario or saved game."""
        imported = import_park(self.view, self.parks.find(park).path.read_bytes(), options)
        created = self.decisions.create_with(name, imported.themes, imported.objects)
        self.announce(ChangeKind.SELECTIONS, created.identifier, (), origin=origin)
        return created, imported.report

    def combination(self, first: int, second: int, operation: Operation) -> Combination:
        return combine(self.view, self.state(first), self.state(second), operation)

    def combination_state(self, combination: Combination) -> SelectionState:
        """How a combination resolves, for previews before anything is saved."""
        return compute_state(self.view, combination.objects, combination.themes)

    def create_combined(self, *, name: str, combination: Combination, origin: str) -> Selection:
        created = self.decisions.create_with(name, combination.themes, combination.objects)
        self.announce(ChangeKind.SELECTIONS, created.identifier, (), origin=origin)
        return created

    def duplicate(self, selection: int, name: str, *, origin: str) -> Selection:
        created = self.decisions.copy(selection, name)
        self.announce(ChangeKind.SELECTIONS, created.identifier, (), origin=origin)
        return created

    def request(self, selection: int, options: InjectionOptions) -> InjectionRequest:
        return InjectionRequest(
            wanted=wanted(self.view, self.state(selection)), options=options, identify=catalog_identity(self.view)
        )

    def preview_export(self, selection: int, *, park: str, name: str, options: InjectionOptions) -> ExportOutcome:
        """Works out what an export would do, without writing anything."""
        source = self.parks.find(park)
        destination = self.parks.destination(source, name)
        injection = inject(self.parks.peeked(source.path), self.request(selection, options))
        return ExportOutcome(destination=destination, injection=injection)

    def export(
        self, selection: int, *, park: str, name: str, options: InjectionOptions, overwrite: bool
    ) -> ExportOutcome:
        """Writes a copy of a landscape, scenario or saved game with the selection worked into it."""
        source = self.parks.find(park)
        destination = self.parks.destination(source, name)
        request = self.request(selection, options)
        injection = export_park(source=source.path, destination=destination, request=request, overwrite=overwrite)
        return ExportOutcome(destination=destination, injection=injection)
