import socket
import webbrowser
from collections.abc import Iterator

import pytest

from objectselector.cli import start_command
from objectselector.cli.serve_command import HOST
from objectselector.settings.model import Settings


@pytest.fixture
def listening_port() -> Iterator[int]:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind((HOST, 0))
        listener.listen()
        yield listener.getsockname()[1]


@pytest.fixture
def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((HOST, 0))
        port: int = probe.getsockname()[1]
    return port


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    urls: list[str] = []
    monkeypatch.setattr(webbrowser, "open", urls.append)
    return urls


@pytest.fixture
def served(monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, bool, bool]]:
    calls: list[tuple[int, bool, bool]] = []

    def fake_serve(settings: Settings, *, port: int, expose: bool, open_browser: bool) -> int:
        calls.append((port, expose, open_browser))
        return 0

    monkeypatch.setattr(start_command, "run_serve_command", fake_serve)
    return calls


def test_running_editor_is_reopened_in_the_browser(
    settings: Settings,
    listening_port: int,
    opened: list[str],
    served: list[tuple[int, bool, bool]],
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert start_command.run_start_command(settings, workers=1, port=listening_port, expose=False) == 0
    assert opened == [f"http://127.0.0.1:{listening_port}"]
    assert served == []
    assert not settings.cache.catalog_file.exists()
    assert "already running" in capsys.readouterr().out


def test_fresh_start_prepares_the_catalog_and_serves_with_the_browser(
    settings: Settings,
    free_port: int,
    opened: list[str],
    served: list[tuple[int, bool, bool]],
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert start_command.run_start_command(settings, workers=1, port=free_port, expose=True) == 0
    assert served == [(free_port, True, True)]
    assert opened == []
    output = capsys.readouterr().out
    assert output.index("4 object files") < output.index("Grouped") < output.index("Keep this window open")


def test_editor_running_tells_an_open_port_from_a_closed_one(listening_port: int, free_port: int) -> None:
    assert start_command.editor_running(listening_port)
    assert not start_command.editor_running(free_port)
