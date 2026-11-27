import socket
import webbrowser
from typing import Final

import uvicorn
from fastapi import FastAPI

from objectselector import messages
from objectselector.catalog.store import CatalogStore
from objectselector.decisions.store import DecisionStore
from objectselector.library.store import LibraryStore
from objectselector.paths import WEB_BUILD_DIRECTORY
from objectselector.server.app import create_app
from objectselector.server.context import open_context
from objectselector.server.live import LiveHub
from objectselector.settings.model import Settings

HOST: Final = "127.0.0.1"
EVERY_ADDRESS: Final = "0.0.0.0"
PROBE_ADDRESS: Final = ("192.0.2.1", 9)
HEARTBEAT_SECONDS: Final = 5.0
LOG_LEVEL: Final = "warning"


def editor_url(port: int) -> str:
    return f"http://{HOST}:{port}"


def network_address() -> str:
    """Finds this computer's address on the local network.

    Pointing a datagram socket at an outside address makes the system pick the network adapter it would use;
    nothing is sent. A computer with no network falls back to its own name.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(PROBE_ADDRESS)
        except OSError:
            return socket.gethostname()
        address: str = probe.getsockname()[0]
        return address


class BrowserOpeningServer(uvicorn.Server):
    """A server that opens the editor in the default browser as soon as it accepts connections."""

    def __init__(self, config: uvicorn.Config, *, url: str) -> None:
        super().__init__(config)
        self.url = url

    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets)
        if self.started:
            webbrowser.open(self.url)


def build_server(app: FastAPI, *, port: int, expose: bool, open_browser: bool) -> uvicorn.Server:
    config = uvicorn.Config(app, host=EVERY_ADDRESS if expose else HOST, port=port, log_level=LOG_LEVEL)
    if open_browser:
        return BrowserOpeningServer(config, url=editor_url(port))
    return uvicorn.Server(config)


def run_serve_command(settings: Settings, *, port: int, expose: bool, open_browser: bool) -> int:
    """Runs the editor for this computer only, or for the whole local network when ``expose`` is set."""
    catalog = CatalogStore(settings.cache.catalog_file)
    decisions = DecisionStore(settings.data.selections_file)
    library = LibraryStore(settings.data.library_file)
    try:
        live = LiveHub(heartbeat_seconds=HEARTBEAT_SECONDS)
        app = create_app(open_context(settings, catalog, decisions, library, live), WEB_BUILD_DIRECTORY)
        print(messages.SERVE_READY.format(url=editor_url(port)), flush=True)
        if expose:
            print(messages.SERVE_EXPOSED.format(url=f"http://{network_address()}:{port}"), flush=True)
        build_server(app, port=port, expose=expose, open_browser=open_browser).run()
    finally:
        library.close()
        decisions.close()
        catalog.close()
    return 0
