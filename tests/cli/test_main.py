from pathlib import Path

import pytest

from objectselector import __version__
from objectselector.cli.main import main


def test_main_succeeds_without_arguments() -> None:
    assert main([]) == 0


def test_version_flag_prints_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_paths_lists_discovered_folders(
    user_directory: Path, game_directory: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--user-directory", str(user_directory), "paths"]) == 0
    assert str(game_directory) in capsys.readouterr().out


def test_paths_reports_missing_game_path(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "config.ini").write_text("[general]\n", encoding="utf-8")
    assert main(["--user-directory", str(tmp_path), "paths"]) == 1
    assert "config.ini" in capsys.readouterr().err
