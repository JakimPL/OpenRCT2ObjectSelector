from pathlib import Path
from typing import Final

from objectselector.browse.selection import selected_references
from objectselector.browse.states import SelectionState, compute_state
from objectselector.browse.view import CatalogView, ObjectEntry, ThemeEntry
from objectselector.decisions.model import Decision, Selection
from objectselector.decisions.store import DecisionStore
from objectselector.errors import InvalidParkNameError, UnknownObjectError, UnknownTemplateError
from objectselector.export.park_export import ExportReport, export_park
from objectselector.paths import OpenRCT2Layout

FORBIDDEN_NAME_CHARACTERS: Final = frozenset(r'<>:"/\|?*')


class EditorService:
    """What the editor can ask and do: read the catalog, record decisions and export parks.

    Resolved states are cached per selection and dropped whenever a decision in that selection changes.
    """

    def __init__(self, view: CatalogView, decisions: DecisionStore, openrct2: OpenRCT2Layout) -> None:
        self.view = view
        self.decisions = decisions
        self.openrct2 = openrct2
        self.cached: dict[int, SelectionState] = {}

    def state(self, selection: int) -> SelectionState:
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
        previous = self.decisions.set_objects(selection, changes)
        self.cached.pop(selection, None)
        return previous

    def decide_theme(self, selection: int, key: str, decision: Decision | None) -> Decision | None:
        """Changes only the theme's own decision; objects with their own choice keep it. Returns the previous one."""
        self.theme(key)
        previous = self.decisions.set_theme(selection, key, decision)
        self.cached.pop(selection, None)
        return previous

    def templates(self) -> list[Path]:
        directory = self.openrct2.landscape_directory
        return sorted(directory.glob("*.park")) if directory.is_dir() else []

    def export(self, selection: int, *, name: str, template: str, overwrite: bool) -> tuple[Path, ExportReport]:
        cleaned = name.strip()
        if not cleaned or cleaned.startswith(".") or FORBIDDEN_NAME_CHARACTERS & set(cleaned):
            raise InvalidParkNameError()
        if template not in {path.name for path in self.templates()}:
            raise UnknownTemplateError(template)
        destination = self.openrct2.landscape_path(Path(cleaned))
        references = selected_references(self.view, self.state(selection))
        report = export_park(
            template=self.openrct2.landscape_directory / template,
            destination=destination,
            selection=references,
            overwrite=overwrite,
        )
        return destination, report
