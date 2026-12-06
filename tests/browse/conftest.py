from collections.abc import Iterator
from pathlib import Path

import pytest

from objectselector.browse.changes import Change
from objectselector.browse.service import EditorService
from objectselector.browse.view import CatalogView, ObjectEntry
from objectselector.custom_palettes.store import CustomPaletteStore
from objectselector.custom_themes.store import CustomThemeStore
from objectselector.decisions.store import DecisionStore
from objectselector.library.model import Removal
from objectselector.library.store import LibraryStore
from objectselector.paths import OpenRCT2Layout
from objectselector.user_data import UserData
from tests.conftest import FixedPictures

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
def openrct2(tmp_path: Path) -> OpenRCT2Layout:
    """OpenRCT2 folders that hold no parks yet."""
    return OpenRCT2Layout(user_directory=tmp_path / "user", install_directory=tmp_path / "install")


@pytest.fixture
def data(
    library: LibraryStore, custom_themes: CustomThemeStore, custom_palettes: CustomPaletteStore, tmp_path: Path
) -> Iterator[UserData]:
    """The user's stores, with an empty selections file."""
    decisions = DecisionStore(tmp_path / "selections.sqlite")
    yield UserData(decisions=decisions, library=library, custom_themes=custom_themes, custom_palettes=custom_palettes)
    decisions.close()


@pytest.fixture
def service(
    view: CatalogView, data: UserData, openrct2: OpenRCT2Layout, listener: RecordingListener, pictures: FixedPictures
) -> EditorService:
    """The editor over ``view``."""
    return EditorService(view, data, openrct2, listener, pictures)


@pytest.fixture
def shared_service(
    shared_view: CatalogView,
    data: UserData,
    openrct2: OpenRCT2Layout,
    listener: RecordingListener,
    pictures: FixedPictures,
) -> EditorService:
    """The editor over a catalog holding a theme someone else exported."""
    return EditorService(shared_view, data, openrct2, listener, pictures)


@pytest.fixture
def palette_service(
    water_view: CatalogView,
    data: UserData,
    openrct2: OpenRCT2Layout,
    listener: RecordingListener,
    pictures: FixedPictures,
) -> EditorService:
    """The editor over a catalog holding water objects."""
    return EditorService(water_view, data, openrct2, listener, pictures)


@pytest.fixture
def selection(service: EditorService, listener: RecordingListener) -> int:
    """An empty selection made by editor page ``EDITOR``; the listener starts out having heard nothing."""
    created = service.create("Park", origin=EDITOR).identifier
    listener.changes.clear()
    return created


@pytest.fixture
def files_stay(service: EditorService, monkeypatch: pytest.MonkeyPatch) -> None:
    """Removals leave the files where they are and record nothing, so only the view changes."""

    def take_out(view: CatalogView, entries: tuple[ObjectEntry, ...]) -> list[Removal]:
        return []

    monkeypatch.setattr(service.removals, "take_out", take_out)
