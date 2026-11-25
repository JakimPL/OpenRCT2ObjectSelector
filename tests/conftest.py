from pathlib import Path

import pytest

GAME_DIRECTORY = Path("D:/Games/RCT2")


@pytest.fixture
def game_directory() -> Path:
    return GAME_DIRECTORY


@pytest.fixture
def user_directory(tmp_path: Path) -> Path:
    directory = tmp_path / "OpenRCT2"
    directory.mkdir()
    (directory / "config.ini").write_text(
        f'[general]\nautosave = 1\ngame_path = "{GAME_DIRECTORY.as_posix()}"\n', encoding="utf-8"
    )
    return directory
