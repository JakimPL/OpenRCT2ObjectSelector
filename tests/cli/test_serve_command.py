import pytest
import uvicorn
from fastapi import FastAPI

from objectselector.cli import serve_command
from objectselector.settings.model import Settings


def test_serve_starts_the_editor(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    started: list[int] = []

    def fake_run(app: FastAPI, *, host: str, port: int, log_level: str) -> None:
        assert isinstance(app, FastAPI) and host == serve_command.HOST and log_level
        started.append(port)

    monkeypatch.setattr(uvicorn, "run", fake_run)
    assert serve_command.run_serve_command(settings, port=9000) == 0
    assert started == [9000]
    assert "http://127.0.0.1:9000" in capsys.readouterr().out
