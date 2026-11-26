from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from objectselector.browse.changes import Change, ChangeKind, ChangeListener
from objectselector.browse.injecting import catalog_identity, wanted
from objectselector.browse.parks import ParkFiles
from objectselector.browse.states import SelectionState
from objectselector.browse.view import CatalogView
from objectselector.decisions.store import DecisionStore
from objectselector.export.injection import InjectionOptions
from objectselector.export.park_export import Injection, InjectionRequest, export_park, inject
from objectselector.export.settings import ExportSettings


@dataclass(frozen=True)
class ExportOutcome:
    """Where an export goes and what it does to the park."""

    destination: Path
    injection: Injection


class ParkExports:
    """Works a selection into a copy of a park, and remembers how each selection was set up for export.

    ``state`` resolves a selection the way the editor shows it, so an export writes exactly what the editor shows.
    """

    def __init__(
        self,
        view: CatalogView,
        parks: ParkFiles,
        decisions: DecisionStore,
        listener: ChangeListener,
        state: Callable[[int], SelectionState],
    ) -> None:
        self.view = view
        self.parks = parks
        self.decisions = decisions
        self.listener = listener
        self.state = state

    def settings(self, selection: int) -> ExportSettings | None:
        return self.decisions.export_settings(selection)

    def save_settings(self, selection: int, settings: ExportSettings, *, origin: str) -> None:
        self.decisions.save_export_settings(selection, settings)
        self.listener.changed(Change(kind=ChangeKind.EXPORT_SETTINGS, selection=selection, keys=(), origin=origin))

    def request(self, selection: int, options: InjectionOptions) -> InjectionRequest:
        return InjectionRequest(
            wanted=wanted(self.view, self.state(selection)), options=options, identify=catalog_identity(self.view)
        )

    def preview(self, selection: int, *, park: str, name: str, options: InjectionOptions) -> ExportOutcome:
        """Works out what an export would do, writing nothing."""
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
