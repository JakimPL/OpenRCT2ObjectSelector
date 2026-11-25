from pathlib import Path

import pytest

from objectselector.errors import GamePathMissingError
from objectselector.settings.model import discover_settings


def test_discover_settings_reads_game_directory(user_directory: Path, game_directory: Path, tmp_path: Path) -> None:
    settings = discover_settings(
        user_directory=user_directory, install_directory=tmp_path / "install", cache_directory=tmp_path / "cache"
    )
    assert settings.rct2.game_directory == game_directory
    assert settings.openrct2.object_directory == user_directory / "object"
    assert settings.cache.catalog_file.parent == tmp_path / "cache"


def test_discover_settings_requires_game_path(tmp_path: Path) -> None:
    (tmp_path / "config.ini").write_text("[general]\n", encoding="utf-8")
    with pytest.raises(GamePathMissingError):
        discover_settings(user_directory=tmp_path, install_directory=tmp_path, cache_directory=tmp_path)
