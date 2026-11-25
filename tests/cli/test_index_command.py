import pytest

from objectselector.cli.index_command import run_index_command
from objectselector.settings.model import Settings


def test_index_command_reports_counts(settings: Settings, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_index_command(settings, workers=1) == 0
    assert "4 object files" in capsys.readouterr().out
