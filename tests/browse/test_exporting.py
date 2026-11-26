from objectselector.browse.changes import Change, ChangeKind
from objectselector.browse.service import EditorService
from objectselector.export.settings import ExportSettings
from tests.browse.conftest import EDITOR, RecordingListener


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
