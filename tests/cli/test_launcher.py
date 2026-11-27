import builtins
from collections.abc import Sequence
from dataclasses import dataclass

import pytest

from objectselector.cli import launcher


@dataclass(frozen=True)
class LaunchCase:
    arguments: list[str]
    exit_code: int
    expected_command: list[str]
    waits_for_enter: bool


class CommandFailure(RuntimeError):
    pass


@pytest.fixture
def prompts(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    shown: list[str] = []

    def fake_input(prompt: str) -> str:
        shown.append(prompt)
        return ""

    monkeypatch.setattr(builtins, "input", fake_input)
    return shown


@pytest.mark.parametrize(
    "case",
    [
        LaunchCase(arguments=[], exit_code=0, expected_command=["start"], waits_for_enter=False),
        LaunchCase(arguments=[], exit_code=1, expected_command=["start"], waits_for_enter=True),
        LaunchCase(arguments=["paths"], exit_code=1, expected_command=["paths"], waits_for_enter=False),
    ],
)
def test_launch_starts_the_editor_on_double_click_and_waits_after_failure(
    case: LaunchCase, prompts: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    commands: list[list[str]] = []

    def fake_main(arguments: Sequence[str]) -> int:
        commands.append(list(arguments))
        return case.exit_code

    monkeypatch.setattr(launcher, "main", fake_main)
    assert launcher.launch(case.arguments) == case.exit_code
    assert commands == [case.expected_command]
    assert bool(prompts) is case.waits_for_enter


def test_launch_keeps_the_window_open_when_the_editor_crashes(
    prompts: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def crashing_main(arguments: Sequence[str]) -> int:
        raise CommandFailure(arguments)

    monkeypatch.setattr(launcher, "main", crashing_main)
    with pytest.raises(CommandFailure):
        launcher.launch([])
    assert len(prompts) == 1
