from objectselector.browse.changes import Change, ChangeKind
from objectselector.browse.service import EditorService
from objectselector.decisions.model import Decision
from objectselector.export.injection import (
    InjectionOptions,
    KeptPassive,
    NewRides,
    Outcome,
    UnusedUndecided,
    UsedUndecided,
)
from objectselector.export.settings import ExportSettings
from objectselector.formats.park.container import ParkContainer, write_park
from objectselector.paths import OpenRCT2Layout
from tests.browse.conftest import EDITOR, RecordingListener
from tests.fixtures.palettes import BLUE_WATER

TOWER = "json:a.scenery_small.tower"


class TestExportSettingsScenario:
    """A selection remembers how it was set up for export, and copies take that setup along."""

    def test_saved_settings_are_read_back_and_reported(
        self, service: EditorService, listener: RecordingListener, selection: int, export_settings: ExportSettings
    ) -> None:
        assert service.exports.settings(selection) is None
        service.exports.save_settings(selection, export_settings, origin=EDITOR)
        assert service.exports.settings(selection) == export_settings
        assert listener.changes == [
            Change(kind=ChangeKind.EXPORT_SETTINGS, selection=selection, keys=(), origin=EDITOR)
        ]

    def test_a_copy_keeps_the_export_settings(
        self, service: EditorService, selection: int, export_settings: ExportSettings
    ) -> None:
        service.exports.save_settings(selection, export_settings, origin=EDITOR)
        copy = service.duplicate(selection, "Copy", origin=EDITOR).identifier
        assert service.exports.settings(copy) == export_settings


class TestThemeTabScenario:
    """A kept theme of yours is installed as a game tab before the park is written, and only when it changed."""

    def test_the_tab_is_previewed_then_installed_once(
        self,
        service: EditorService,
        selection: int,
        openrct2: OpenRCT2Layout,
        container: ParkContainer,
        export_settings: ExportSettings,
    ) -> None:
        openrct2.landscape_directory.mkdir(parents=True)
        (openrct2.landscape_directory / "Empty.park").write_bytes(write_park(container))
        key = service.yours.themes.create("Village", origin=EDITOR).key
        service.yours.themes.change(key, [TOWER], wanted=True, all_colors=False, origin=EDITOR)
        service.decide_themes(selection, {key: Decision.KEEP}, origin=EDITOR)
        options = InjectionOptions(
            new_rides=NewRides.AVAILABLE,
            unused_undecided=UnusedUndecided.KEEP,
            used_undecided=UsedUndecided.LEAVE,
            kept_passive=KeptPassive.LEAVE,
        )
        park = "landscape/Empty.park"
        preview = service.exports.preview(selection, park=park, name="Village", options=options)
        assert preview.tabs == ["Village"]
        assert not openrct2.generated_object_directory.exists()
        exported = service.exports.export(selection, park=park, name="Village", options=options, overwrite=False)
        assert exported.tabs == ["Village"]
        assert "Village" in exported.injection.report.of(Outcome.ADDED)
        assert len(list(openrct2.generated_object_directory.glob("*.parkobj"))) == 1
        again = service.exports.export(selection, park=park, name="Village 2", options=options, overwrite=False)
        assert again.tabs == []


class TestPaletteExportScenario:
    """A kept palette of yours is installed as a water object before the park is written, and takes the park's water."""

    def test_the_palette_is_installed_and_placed_in_the_park(
        self,
        palette_service: EditorService,
        selection: int,
        openrct2: OpenRCT2Layout,
        container: ParkContainer,
    ) -> None:
        openrct2.landscape_directory.mkdir(parents=True)
        (openrct2.landscape_directory / "Empty.park").write_bytes(write_park(container))
        key = palette_service.yours.palettes.create(BLUE_WATER, origin=EDITOR).key
        palette_service.decide_objects(selection, {key: Decision.KEEP}, origin=EDITOR)
        options = InjectionOptions(
            new_rides=NewRides.AVAILABLE,
            unused_undecided=UnusedUndecided.KEEP,
            used_undecided=UsedUndecided.LEAVE,
            kept_passive=KeptPassive.LEAVE,
        )
        park = "landscape/Empty.park"
        preview = palette_service.exports.preview(selection, park=park, name="Autumn", options=options)
        assert (preview.palettes, preview.tabs) == (["New palette"], [])
        exported = palette_service.exports.export(selection, park=park, name="Autumn", options=options, overwrite=False)
        assert exported.palettes == ["New palette"]
        assert any("New palette" in names for names in exported.injection.report.names.values())
        assert len(list(openrct2.generated_object_directory.glob("objectselector.water.*.parkobj"))) == 1
