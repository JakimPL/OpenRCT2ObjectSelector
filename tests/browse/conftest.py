from collections.abc import Iterator
from pathlib import Path

import pytest

from objectselector.browse.changes import Change
from objectselector.browse.service import EditorService
from objectselector.browse.view import CatalogView
from objectselector.custom_themes.store import CustomThemeStore
from objectselector.decisions.store import DecisionStore
from objectselector.library.store import LibraryStore
from objectselector.paths import OpenRCT2Layout
from objectselector.user_data import UserData

EDITOR = "editor-one"


class RecordingListener:
    """Keeps every change it hears about, in order."""

    def __init__(self) -> None:
        self.changes: list[Change] = []

    def changed(self, change: Change) -> None:
        self.changes.append(change)


@pytest.fixture
def listener() -> RecordingListener:
    return RecordingListener()


@pytest.fixture
def service(
    view: CatalogView,
    listener: RecordingListener,
    library: LibraryStore,
    custom_themes: CustomThemeStore,
    tmp_path: Path,
) -> Iterator[EditorService]:
    """The editor over ``view``, with an empty selections file and OpenRCT2 folders holding no parks."""
    decisions = DecisionStore(tmp_path / "selections.sqlite")
    openrct2 = OpenRCT2Layout(user_directory=tmp_path / "user", install_directory=tmp_path / "install")
    data = UserData(decisions=decisions, library=library, custom_themes=custom_themes)
    yield EditorService(view, data, openrct2, listener)
    decisions.close()


@pytest.fixture
def selection(service: EditorService, listener: RecordingListener) -> int:
    """An empty selection made by editor page ``EDITOR``; the listener starts out having heard nothing."""
    created = service.create("Park", origin=EDITOR).identifier
    listener.changes.clear()
    return created
