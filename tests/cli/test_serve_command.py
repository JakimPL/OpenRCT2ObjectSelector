import asyncio
import webbrowser
from typing import Final

import pytest
import uvicorn
from fastapi import FastAPI

from objectselector.cli import serve_command
from objectselector.settings.model import Settings

STARTUP_TIMEOUT_SECONDS: Final = 10.0
STARTUP_POLL_SECONDS: Final = 0.01


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, int, bool]]:
    servers: list[tuple[str, int, bool]] = []

    def fake_run(server: uvicorn.Server) -> None:
        assert isinstance(server.config.app, FastAPI)
        opens_browser = isinstance(server, serve_command.BrowserOpeningServer)
        servers.append((server.config.host, server.config.port, opens_browser))

    monkeypatch.setattr(uvicorn.Server, "run", fake_run)
    return servers


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    urls: list[str] = []
    monkeypatch.setattr(webbrowser, "open", urls.append)
    return urls


def test_serve_starts_the_editor(
    settings: Settings, started: list[tuple[str, int, bool]], capsys: pytest.CaptureFixture[str]
) -> None:
    assert serve_command.run_serve_command(settings, port=9000, expose=False, open_browser=False) == 0
    assert started == [("127.0.0.1", 9000, False)]
    output = capsys.readouterr().out
    assert "http://127.0.0.1:9000" in output
    assert "no password" not in output


def test_exposed_editor_listens_on_the_network_and_says_so(
    settings: Settings,
    started: list[tuple[str, int, bool]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(serve_command, "network_address", lambda: "192.168.1.20")
    assert serve_command.run_serve_command(settings, port=9000, expose=True, open_browser=False) == 0
    assert started == [("0.0.0.0", 9000, False)]
    output = capsys.readouterr().out
    assert "http://192.168.1.20:9000" in output
    assert "no password" in output


def test_serve_with_open_uses_a_browser_opening_server(
    settings: Settings, started: list[tuple[str, int, bool]]
) -> None:
    assert serve_command.run_serve_command(settings, port=9000, expose=False, open_browser=True) == 0
    assert started == [("127.0.0.1", 9000, True)]


async def start_and_stop(server: uvicorn.Server) -> None:
    serving = asyncio.create_task(server.serve())
    while not server.started:
        await asyncio.sleep(STARTUP_POLL_SECONDS)
    server.should_exit = True
    await serving


def test_browser_opens_once_the_server_listens(opened: list[str]) -> None:
    config = uvicorn.Config(FastAPI(), host=serve_command.HOST, port=0, log_level=serve_command.LOG_LEVEL)
    server = serve_command.BrowserOpeningServer(config, url="http://127.0.0.1:9000")
    asyncio.run(asyncio.wait_for(start_and_stop(server), STARTUP_TIMEOUT_SECONDS))
    assert opened == ["http://127.0.0.1:9000"]
