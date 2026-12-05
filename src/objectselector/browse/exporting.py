from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from objectselector.browse.changes import Change, ChangeKind, ChangeListener
from objectselector.browse.injecting import catalog_identity, kept_custom_themes, kept_palettes, wanted
from objectselector.browse.parks import ParkFiles
from objectselector.browse.snapshot import Snapshot
from objectselector.custom_palettes.installation import PaletteInstaller
from objectselector.custom_themes.installation import TabInstaller
from objectselector.decisions.store import DecisionStore
from objectselector.export.injection import InjectionOptions
from objectselector.export.park_export import Injection, InjectionRequest, export_park, inject
from objectselector.export.settings import ExportSettings


@dataclass(frozen=True)
class ExportOutcome:
    """Where an export goes, what it does to the park, and which themes and palettes of yours it writes as objects."""

    destination: Path
    injection: Injection
    tabs: list[str]
    palettes: list[str]


@dataclass(frozen=True)
class Installers:
    """Install the objects made in the editor: theme tabs and palettes of yours."""

    tabs: TabInstaller
    palettes: PaletteInstaller


class ParkExports:
    """Works a selection into a copy of a park, and remembers how each selection was set up for export.

    ``snapshot`` resolves a selection the way the editor shows it, so an export writes exactly what the editor shows.
    The kept themes and palettes of yours are installed through ``installers`` before the park is written, so every
    object the park lists is in place when the game opens it.
    """

    def __init__(
        self,
        parks: ParkFiles,
        decisions: DecisionStore,
        listener: ChangeListener,
        snapshot: Callable[[int], Snapshot],
        installers: Installers,
    ) -> None:
        self.parks = parks
        self.decisions = decisions
        self.listener = listener
        self.snapshot = snapshot
        self.installers = installers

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
        tabs = self.installers.tabs.pending(kept_custom_themes(snapshot.view, snapshot.state), snapshot.view)
        palettes = self.installers.palettes.pending(kept_palettes(snapshot.view, snapshot.state), snapshot.view)
        return ExportOutcome(destination=destination, injection=injection, tabs=tabs, palettes=palettes)

    def export(
        self, selection: int, *, park: str, name: str, options: InjectionOptions, overwrite: bool
    ) -> ExportOutcome:
        """Writes a copy of a landscape, scenario or saved game with the selection worked into it."""
        source = self.parks.find(park)
        destination = self.parks.destination(source, name)
        snapshot = self.snapshot(selection)
        tabs = self.installers.tabs.install(kept_custom_themes(snapshot.view, snapshot.state), snapshot.view)
        palettes = self.installers.palettes.install(kept_palettes(snapshot.view, snapshot.state), snapshot.view)
        request = self.request(snapshot, options)
        injection = export_park(source=source.path, destination=destination, request=request, overwrite=overwrite)
        return ExportOutcome(destination=destination, injection=injection, tabs=tabs, palettes=palettes)
