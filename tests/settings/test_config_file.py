from dataclasses import dataclass
from pathlib import Path

import pytest

from objectselector.settings.config_file import read_game_path, read_general_value, unquote_value


@dataclass(frozen=True)
class UnquoteCase:
    raw: str
    expected: str


@pytest.mark.parametrize(
    "case",
    [
        UnquoteCase(raw='"D:\\Games\\RCT2"', expected="D:\\Games\\RCT2"),
        UnquoteCase(raw="CUSTOM", expected="CUSTOM"),
        UnquoteCase(raw='" J"', expected=" J"),
        UnquoteCase(raw='"say \\"hi\\""', expected='say "hi"'),
    ],
)
def test_unquote_value(case: UnquoteCase) -> None:
    assert unquote_value(case.raw) == case.expected


def test_read_game_path(user_directory: Path, game_directory: Path) -> None:
    assert read_game_path(user_directory / "config.ini") == game_directory


def test_missing_key_reads_as_none(user_directory: Path) -> None:
    assert read_general_value(user_directory / "config.ini", "rct1_path") is None


def test_empty_game_path_reads_as_none(tmp_path: Path) -> None:
    config_file = tmp_path / "config.ini"
    config_file.write_text('[general]\ngame_path = ""\n', encoding="utf-8")
    assert read_game_path(config_file) is None
