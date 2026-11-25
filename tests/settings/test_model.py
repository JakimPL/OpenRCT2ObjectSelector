from pathlib import Path

import pytest

from objectselector.errors import GamePathMissingError
from objectselector.settings.model import discover_settings


def test_discover_settings_reads_game_directory(user_directory: Path, game_directory: Path, tmp_path: Path) -> None:
    settings = discover_settings(
        user_directory=user_directory,
        install_directory=tmp_path / "install",
        cache_directory=tmp_path / "cache",
        data_directory=tmp_path / "data",
    )
    assert settings.rct2.game_directory == game_directory
    assert settings.openrct2.object_directory == user_directory / "object"
    assert settings.cache.catalog_file.parent == tmp_path / "cache"


def test_discover_settings_reads_optional_rct1_folder(user_directory: Path, tmp_path: Path) -> None:
    config = user_directory / "config.ini"
    config.write_text(config.read_text(encoding="utf-8") + 'rct1_path = "D:/Games/RCT1"\n', encoding="utf-8")
    settings = discover_settings(
        user_directory=user_directory,
        install_directory=tmp_path,
        cache_directory=tmp_path,
        data_directory=tmp_path / "data",
    )
    assert settings.rct1 is not None
    assert settings.rct1.game_directory == Path("D:/Games/RCT1")


def test_discover_settings_requires_game_path(tmp_path: Path) -> None:
    (tmp_path / "config.ini").write_text("[general]\n", encoding="utf-8")
    with pytest.raises(GamePathMissingError):
        discover_settings(
            user_directory=tmp_path,
            install_directory=tmp_path,
            cache_directory=tmp_path,
            data_directory=tmp_path / "data",
        )
