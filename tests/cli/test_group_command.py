import pytest

from objectselector.cli.group_command import run_group_command
from objectselector.cli.index_command import run_index_command
from objectselector.messages import GROUPING_CURRENT
from objectselector.settings.model import Settings


@pytest.fixture
def indexed(settings: Settings) -> Settings:
    run_index_command(settings, workers=1)
    return settings


class TestGroupWhenChangedScenario:
    """Groups a catalog once, then starts again with and without changes to the object files."""

    def test_first_grouping_runs(self, indexed: Settings, capsys: pytest.CaptureFixture[str]) -> None:
        capsys.readouterr()
        assert run_group_command(indexed, only_when_changed=True) == 0
        assert "Grouped 3 readable objects" in capsys.readouterr().out

    def test_unchanged_catalog_keeps_its_groups(self, indexed: Settings, capsys: pytest.CaptureFixture[str]) -> None:
        run_group_command(indexed, only_when_changed=True)
        capsys.readouterr()
        assert run_group_command(indexed, only_when_changed=True) == 0
        output = capsys.readouterr().out
        assert GROUPING_CURRENT in output
        assert "Grouped" not in output

    def test_removed_file_groups_again(self, indexed: Settings, capsys: pytest.CaptureFixture[str]) -> None:
        run_group_command(indexed, only_when_changed=True)
        (indexed.openrct2.object_directory / "TREE1.DAT").unlink()
        run_index_command(indexed, workers=1)
        capsys.readouterr()
        run_group_command(indexed, only_when_changed=True)
        assert "Grouped 2 readable objects" in capsys.readouterr().out

    def test_explicit_grouping_always_runs(self, indexed: Settings, capsys: pytest.CaptureFixture[str]) -> None:
        run_group_command(indexed, only_when_changed=True)
        capsys.readouterr()
        run_group_command(indexed, only_when_changed=False)
        assert "Grouped 3 readable objects" in capsys.readouterr().out
