from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from objectselector.browse.changes import Change, ChangeKind, ChangeListener
from objectselector.browse.injecting import catalog_identity, kept_custom_themes, wanted
from objectselector.browse.parks import ParkFiles
from objectselector.browse.snapshot import Snapshot
from objectselector.custom_themes.installation import TabInstaller
from objectselector.decisions.store import DecisionStore
from objectselector.export.injection import InjectionOptions
from objectselector.export.park_export import Injection, InjectionRequest, export_park, inject
from objectselector.export.settings import ExportSettings


@dataclass(frozen=True)
class ExportOutcome:
    """Where an export goes, what it does to the park, and which themes of yours it writes as game tabs."""

    destination: Path
    injection: Injection
    tabs: list[str]


class ParkExports:
    """Works a selection into a copy of a park, and remembers how each selection was set up for export.

    ``snapshot`` resolves a selection the way the editor shows it, so an export writes exactly what the editor shows.
    The kept themes of yours are installed as scenery groups through ``tabs`` before the park is written, so every
    group the park lists is in place when the game opens it.
    """

    def __init__(
        self,
        parks: ParkFiles,
        decisions: DecisionStore,
        listener: ChangeListener,
        snapshot: Callable[[int], Snapshot],
        tabs: TabInstaller,
    ) -> None:
        self.parks = parks
        self.decisions = decisions
        self.listener = listener
        self.snapshot = snapshot
        self.tabs = tabs

    def settings(self, selection: int) -> ExportSettings | None:
        return self.decisions.export_settings(selection)

    def save_settings(self, selection: int, settings: ExportSettings, *, origin: str) -> None:
        self.decisions.save_export_settings(selection, settings)
        self.listener.changed(Change(kind=ChangeKind.EXPORT_SETTINGS, selection=selection, keys=(), origin=origin))

    @staticmethod
    def request(snapshot: Snapshot, options: InjectionOptions) -> InjectionRequest:
        return InjectionRequest(
            wanted=wanted(snapshot.view, snapshot.state), options=options, identify=catalog_identity(snapshot.view)
        )

    def preview(self, selection: int, *, park: str, name: str, options: InjectionOptions) -> ExportOutcome:
        """Works out what an export would do, writing nothing."""
        source = self.parks.find(park)
        destination = self.parks.destination(source, name)
        snapshot = self.snapshot(selection)
        injection = inject(self.parks.peeked(source.path), self.request(snapshot, options))
        tabs = self.tabs.pending(kept_custom_themes(snapshot.view, snapshot.state), snapshot.view)
        return ExportOutcome(destination=destination, injection=injection, tabs=tabs)

    def export(
        self, selection: int, *, park: str, name: str, options: InjectionOptions, overwrite: bool
    ) -> ExportOutcome:
        """Writes a copy of a landscape, scenario or saved game with the selection worked into it."""
        source = self.parks.find(park)
        destination = self.parks.destination(source, name)
        snapshot = self.snapshot(selection)
        tabs = self.tabs.install(kept_custom_themes(snapshot.view, snapshot.state), snapshot.view)
        request = self.request(snapshot, options)
        injection = export_park(source=source.path, destination=destination, request=request, overwrite=overwrite)
        return ExportOutcome(destination=destination, injection=injection, tabs=tabs)
