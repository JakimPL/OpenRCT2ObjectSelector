from objectselector.browse.changes import LIBRARY_SELECTION, Change, ChangeKind, ChangeListener
from objectselector.browse.combining import Combination, Operation, combine
from objectselector.browse.exporting import ParkExports
from objectselector.browse.importing import ImportOptions, ImportReport, import_park
from objectselector.browse.parks import ParkFiles
from objectselector.browse.removing import LibraryRemovals
from objectselector.browse.state_cache import StateCache
from objectselector.browse.states import SelectionState, compute_state
from objectselector.browse.view import CatalogView, ObjectEntry, ThemeEntry
from objectselector.decisions.model import Decision, RestoreOutcome, Reversal, Selection
from objectselector.decisions.store import DecisionStore
from objectselector.errors import NotRemovableError, UnknownObjectError
from objectselector.library.model import Removal, RemovalScope
from objectselector.library.pruning import pruned
from objectselector.library.store import LibraryStore
from objectselector.paths import OpenRCT2Layout


class EditorService:
    """What the editor can ask and do: read the catalog, record decisions and export parks through ``exports``.

    Resolved states are cached per selection and dropped whenever a decision in that selection changes.
    Every write is reported to the listener once it is saved, naming the editor page that made it.
    Removing objects from the library replaces ``view`` with a copy that leaves them out.
    """

    def __init__(
        self,
        view: CatalogView,
        decisions: DecisionStore,
        openrct2: OpenRCT2Layout,
        listener: ChangeListener,
        library: LibraryStore,
    ) -> None:
        self.view = view
        self.decisions = decisions
        self.parks = ParkFiles(openrct2)
        self.removals = LibraryRemovals(openrct2, library)
        self.listener = listener
        self.states = StateCache()
        self.exports = ParkExports(view, self.parks, decisions, listener, self.state)

    def state(self, selection: int) -> SelectionState:
        """The resolved state of a selection, as the editor shows it.

        Raises:
            UnknownSelectionError: there is no such selection.
        """
        self.decisions.selection(selection)
        return self.states.get(
            selection,
            lambda: compute_state(
                self.view, self.decisions.object_decisions(selection), self.decisions.theme_decisions(selection)
            ),
        )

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
        with self.states.lock:
            self.decisions.delete(selection)
            self.states.drop(selection)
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
        with self.states.lock:
            previous = self.decisions.set_objects(selection, changes)
            self.states.drop(selection)
        self.announce(ChangeKind.OBJECTS, selection, tuple(changes), origin=origin)
        return previous

    def decide_theme(self, selection: int, key: str, decision: Decision | None, *, origin: str) -> Decision | None:
        """Changes only the theme's own decision; objects with their own choice keep it. Returns the previous one."""
        self.theme(key)
        with self.states.lock:
            previous = self.decisions.set_theme(selection, key, decision)
            self.states.drop(selection)
        self.announce(ChangeKind.THEMES, selection, (key,), origin=origin)
        return previous

    def restore_objects(self, selection: int, reversals: dict[str, Reversal], *, origin: str) -> RestoreOutcome:
        """Undoes object decisions, keeping the ones someone changed again since."""
        for key in reversals:
            self.object(key)
        with self.states.lock:
            outcome = self.decisions.restore_objects(selection, reversals)
            self.states.drop(selection)
        if outcome.restored:
            self.announce(ChangeKind.OBJECTS, selection, outcome.restored, origin=origin)
        return outcome

    def restore_theme(self, selection: int, key: str, reversal: Reversal, *, origin: str) -> RestoreOutcome:
        """Undoes a theme decision unless someone changed it again since."""
        self.theme(key)
        with self.states.lock:
            outcome = self.decisions.restore_theme(selection, key, reversal)
            self.states.drop(selection)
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

    def removal_plan(self, key: str, scope: RemovalScope) -> list[str]:
        """The objects a removal would take out of the library; objects shipped with OpenRCT2 always stay.

        Raises:
            NotRemovableError: nothing within ``scope`` can be removed.
        """
        entry = self.object(key)
        match scope:
            case RemovalScope.OBJECT:
                candidates = [key]
            case RemovalScope.COLOR_SET:
                candidates = self.view.sets[entry.set_key]
            case RemovalScope.THEME_AND_OBJECTS:
                candidates = [key, *self.theme(key).members]
        removable = [candidate for candidate in candidates if self.view.removable(candidate)]
        if not removable:
            raise NotRemovableError(entry.name)
        return removable

    def remove_from_library(self, key: str, scope: RemovalScope, *, origin: str) -> list[Removal]:
        """Moves the objects' files into the quarantine folder, records the removal and leaves them out of the view."""
        entries = [self.view.objects[candidate] for candidate in self.removal_plan(key, scope)]
        removals = self.removals.take_out(self.view, entries)
        with self.states.lock:
            self.view = pruned(self.view, {entry.key for entry in entries})
            self.exports.view = self.view
            self.states.clear()
        self.announce(ChangeKind.LIBRARY, LIBRARY_SELECTION, tuple(entry.key for entry in entries), origin=origin)
        return removals
