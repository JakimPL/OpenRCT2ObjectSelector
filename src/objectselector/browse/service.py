from collections.abc import Callable
from dataclasses import dataclass

from objectselector.browse.changes import ALL_SELECTIONS, Change, ChangeKind, ChangeListener
from objectselector.browse.combining import Combination, Operation, combine
from objectselector.browse.exporting import Installers, ParkExports
from objectselector.browse.importing import ImportOptions, ImportReport, import_park
from objectselector.browse.one_water import with_one_water
from objectselector.browse.palette_builder import PaletteBuilder
from objectselector.browse.parks import ParkFiles
from objectselector.browse.removing import LibraryRemovals
from objectselector.browse.snapshot import Snapshot
from objectselector.browse.state_cache import StateCache
from objectselector.browse.states import compute_state
from objectselector.browse.theme_builder import ThemeBuilder
from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.custom_palettes.installation import PaletteInstaller
from objectselector.custom_themes.installation import IconPictures, TabInstaller
from objectselector.decisions.model import Decision, RestoreOutcome, Reversal, Selection
from objectselector.errors import NotRemovableError
from objectselector.export.generated import GeneratedWriter
from objectselector.library.model import Removal, RemovalScope
from objectselector.library.pruning import pruned
from objectselector.paths import OpenRCT2Layout
from objectselector.user_data import UserData


@dataclass(frozen=True)
class YourWork:
    """Builds what the user makes in the editor and every selection shares: themes and palettes of yours."""

    themes: ThemeBuilder
    palettes: PaletteBuilder


class EditorService:
    """What the editor can ask and do: read the catalog, record decisions, export parks through ``exports``, and
    build themes and palettes of yours through ``yours``.

    Resolved states are cached per selection, as snapshots paired with the view they came from, and dropped
    whenever a decision in that selection changes. Every write is reported to the listener once it is saved,
    naming the editor page that made it. Removing objects from the library, and every change to a theme or palette of yours,
    replaces ``view`` with a new copy, so a request that reads both the view and a state takes them from one
    snapshot.
    """

    def __init__(
        self,
        view: CatalogView,
        data: UserData,
        openrct2: OpenRCT2Layout,
        listener: ChangeListener,
        pictures: IconPictures,
    ) -> None:
        self.view = view
        self.decisions = data.decisions
        self.removals = LibraryRemovals(openrct2, data.library)
        self.listener = listener
        self.states = StateCache()
        writer = GeneratedWriter()
        installers = Installers(
            tabs=TabInstaller(openrct2.generated_object_directory, pictures, writer),
            palettes=PaletteInstaller(openrct2.generated_object_directory, writer),
        )
        self.exports = ParkExports(ParkFiles(openrct2), data.decisions, listener, self.snapshot, installers)
        self.yours = YourWork(
            themes=ThemeBuilder(data.custom_themes, data.decisions, self, listener),
            palettes=PaletteBuilder(data.custom_palettes, data.decisions, self, listener),
        )

    def snapshot(self, selection: int) -> Snapshot:
        """The resolved state of a selection, as the editor shows it, with the view it was resolved from.

        Raises:
            UnknownSelectionError: there is no such selection.
        """
        self.decisions.selection(selection)
        return self.states.get(selection, lambda: self.resolve(selection))

    def resolve(self, selection: int) -> Snapshot:
        view = self.view
        state = compute_state(
            view, self.decisions.object_decisions(selection), self.decisions.theme_decisions(selection)
        )
        return Snapshot(view=view, state=state)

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
        return self.view.object(key)

    def decide_objects(
        self, selection: int, changes: dict[str, Decision | None], *, origin: str
    ) -> dict[str, Decision | None]:
        """Writes object decisions and returns the previous ones, so the editor can undo them.

        Keeping one water object switches the park to it: other kept water objects become undecided, and their
        previous decisions come back with the rest, so one undo restores them.
        """
        for key in changes:
            self.object(key)
        with self.states.lock:
            widened = with_one_water(self.view, self.decisions.object_decisions(selection), changes)
            previous = self.decisions.set_objects(selection, widened)
            self.states.drop(selection)
        self.announce(ChangeKind.OBJECTS, selection, tuple(widened), origin=origin)
        return previous

    def decide_theme(self, selection: int, key: str, decision: Decision | None, *, origin: str) -> Decision | None:
        """Changes only the theme's own decision; objects with their own choice keep it. Returns the previous one."""
        self.view.theme(key)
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
        self.view.theme(key)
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
        imported = import_park(self.view, self.exports.parks.find(park).path.read_bytes(), options)
        created = self.decisions.create_with(name, imported.themes, imported.objects)
        self.announce(ChangeKind.SELECTIONS, created.identifier, (), origin=origin)
        return created, imported.report

    def combination(self, first: int, second: int, operation: Operation) -> Combination:
        with self.states.lock:
            one, other = self.snapshot(first), self.snapshot(second)
        return combine(one.view, one.state, other.state, operation)

    def combination_snapshot(self, combination: Combination) -> Snapshot:
        """How a combination resolves, for previews before anything is saved."""
        view = self.view
        return Snapshot(view=view, state=compute_state(view, combination.objects, combination.themes))

    def create_combined(self, *, name: str, combination: Combination, origin: str) -> Selection:
        created = self.decisions.create_with(name, combination.themes, combination.objects)
        self.announce(ChangeKind.SELECTIONS, created.identifier, (), origin=origin)
        return created

    def duplicate(self, selection: int, name: str, *, origin: str) -> Selection:
        created = self.decisions.copy(selection, name)
        self.announce(ChangeKind.SELECTIONS, created.identifier, (), origin=origin)
        return created

    def removal_plan(self, key: str, scope: RemovalScope) -> list[ObjectEntry]:
        """The objects a removal would take out of the library; objects shipped with OpenRCT2 always stay.

        Raises:
            UnknownObjectError: the view holds no such object, or no such theme for a theme scope.
            NotRemovableError: nothing within ``scope`` can be removed.
        """
        view = self.view
        entry = view.object(key)
        match scope:
            case RemovalScope.OBJECT:
                candidates = [key]
            case RemovalScope.COLOR_SET:
                candidates = view.color_set(key)
            case RemovalScope.THEME_AND_OBJECTS:
                candidates = [key, *view.theme(key).members]
        removable = [view.objects[candidate] for candidate in candidates if view.removable(candidate)]
        if not removable:
            raise NotRemovableError(entry.name)
        return removable

    def remove_from_library(self, key: str, scope: RemovalScope, *, origin: str) -> list[Removal]:
        """Moves the objects' files into the quarantine folder, records the removal and leaves them out of the view.

        Removals run one at a time, so two pages removing the same object move its files once.
        """
        with self.removals.lock:
            entries = self.removal_plan(key, scope)
            removals = self.removals.take_out(self.view, entries)
            keys = {entry.key for entry in entries}
            self.reshape(
                lambda: None, lambda view: self.yours.palettes.linked(self.yours.themes.linked(pruned(view, keys)))
            )
        self.announce(ChangeKind.LIBRARY, ALL_SELECTIONS, tuple(entry.key for entry in entries), origin=origin)
        return removals

    def reshape[Result](self, write: Callable[[], Result], change: Callable[[CatalogView], CatalogView]) -> Result:
        """Saves a change that reshapes the catalog and swaps in the reshaped view, as one step for every reader.

        Cached states belong to the old view, so they are all dropped.
        """
        with self.states.lock:
            result = write()
            self.view = change(self.view)
            self.states.clear()
        return result
