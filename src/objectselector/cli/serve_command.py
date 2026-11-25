from typing import Final

import uvicorn

from objectselector import messages
from objectselector.catalog.store import CatalogStore
from objectselector.decisions.store import DecisionStore
from objectselector.paths import WEB_BUILD_DIRECTORY
from objectselector.server.app import create_app
from objectselector.server.context import open_context
from objectselector.settings.model import Settings

HOST: Final = "127.0.0.1"


def run_serve_command(settings: Settings, *, port: int) -> int:
    catalog = CatalogStore(settings.cache.catalog_file)
    decisions = DecisionStore(settings.data.selections_file)
    try:
        app = create_app(open_context(settings, catalog, decisions), WEB_BUILD_DIRECTORY)
        print(messages.SERVE_READY.format(url=f"http://{HOST}:{port}"), flush=True)
        uvicorn.run(app, host=HOST, port=port, log_level="warning")
    finally:
        decisions.close()
        catalog.close()
    return 0
