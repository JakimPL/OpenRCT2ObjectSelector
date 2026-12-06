import subprocess
import sys
from pathlib import Path

import pytest

from objectselector import desktop
from objectselector.errors import NoFileManagerError

PARK = Path("parks") / "Mine.park"


@pytest.mark.parametrize(
    ("platform", "command"),
    [
        ("win32", ["explorer", "/select,", str(PARK)]),
        ("darwin", ["open", "-R", str(PARK)]),
        ("linux", ["xdg-open", "parks"]),
    ],
)
def test_each_system_opens_its_own_file_manager(
    monkeypatch: pytest.MonkeyPatch, platform: str, command: list[str]
) -> None:
    monkeypatch.setattr(sys, "platform", platform)
    assert desktop.reveal_command(PARK) == command


def test_reveal_runs_the_command(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def run(command: list[str], check: bool) -> None:
        assert not check
        calls.append(command)

    monkeypatch.setattr(subprocess, "run", run)
    desktop.reveal(PARK)
    assert calls == [desktop.reveal_command(PARK)]


def test_a_missing_file_manager_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    def run(command: list[str], check: bool) -> None:
        raise FileNotFoundError(command[0])

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(NoFileManagerError):
        desktop.reveal(PARK)
