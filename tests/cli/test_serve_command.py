import pytest
import uvicorn
from fastapi import FastAPI

from objectselector.cli import serve_command
from objectselector.settings.model import Settings


def test_serve_starts_the_editor(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    started: list[tuple[str, int]] = []

    def fake_run(app: FastAPI, *, host: str, port: int, log_level: str) -> None:
        assert isinstance(app, FastAPI) and log_level
        started.append((host, port))

    monkeypatch.setattr(uvicorn, "run", fake_run)
    assert serve_command.run_serve_command(settings, port=9000, expose=False) == 0
    assert started == [("127.0.0.1", 9000)]
    output = capsys.readouterr().out
    assert "http://127.0.0.1:9000" in output
    assert "no password" not in output


def test_exposed_editor_listens_on_the_network_and_says_so(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    started: list[tuple[str, int]] = []

    def fake_run(app: FastAPI, *, host: str, port: int, log_level: str) -> None:
        assert isinstance(app, FastAPI) and log_level
        started.append((host, port))

    monkeypatch.setattr(uvicorn, "run", fake_run)
    monkeypatch.setattr(serve_command, "network_address", lambda: "192.168.1.20")
    assert serve_command.run_serve_command(settings, port=9000, expose=True) == 0
    assert started == [("0.0.0.0", 9000)]
    output = capsys.readouterr().out
    assert "http://192.168.1.20:9000" in output
    assert "no password" in output
