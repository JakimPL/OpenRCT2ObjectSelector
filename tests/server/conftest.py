from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from objectselector.catalog.indexer import run_index
from objectselector.catalog.store import CatalogStore
from objectselector.custom_palettes.store import CustomPaletteStore
from objectselector.custom_themes.store import CustomThemeStore
from objectselector.decisions.store import DecisionStore
from objectselector.formats.park.container import ParkContainer, write_park
from objectselector.library.store import LibraryStore
from objectselector.server.app import CLIENT_HEADER, create_app
from objectselector.server.context import open_context
from objectselector.server.live import LiveHub
from objectselector.settings.model import Settings
from objectselector.similarity.analysis import run_grouping
from objectselector.similarity.store import SimilarityStore
from objectselector.themes.analysis import run_theme_analysis
from objectselector.themes.store import ThemeStore
from objectselector.user_data import UserData

EDITOR = "editor-one"
HEARTBEAT_SECONDS = 0.05


@pytest.fixture
def live() -> LiveHub:
    return LiveHub(heartbeat_seconds=HEARTBEAT_SECONDS)


@pytest.fixture
def client(
    settings: Settings,
    container: ParkContainer,
    live: LiveHub,
    library: LibraryStore,
    custom_themes: CustomThemeStore,
    custom_palettes: CustomPaletteStore,
    tmp_path: Path,
) -> Iterator[TestClient]:
    """The editor over an indexed test installation, with one empty landscape, speaking as editor page ``EDITOR``."""
    catalog = CatalogStore(settings.cache.catalog_file)
    run_index(settings, catalog, workers=1)
    similarity = SimilarityStore(catalog.connection)
    run_grouping(catalog, similarity)
    run_theme_analysis(catalog, similarity, ThemeStore(catalog.connection))
    settings.openrct2.landscape_directory.mkdir(parents=True)
    (settings.openrct2.landscape_directory / "Empty.park").write_bytes(write_park(container))
    decisions = DecisionStore(settings.data.selections_file)
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<p>editor</p>", encoding="utf-8")
    app = create_app(
        open_context(
            settings,
            catalog,
            UserData(
                decisions=decisions,
                library=library,
                custom_themes=custom_themes,
                custom_palettes=custom_palettes,
            ),
            live,
        ),
        web,
    )
    with TestClient(app, headers={CLIENT_HEADER: EDITOR}) as test_client:
        yield test_client
    decisions.close()
    catalog.close()
