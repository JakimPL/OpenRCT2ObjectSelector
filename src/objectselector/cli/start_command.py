import socket
import webbrowser
from typing import Final

from objectselector import messages
from objectselector.cli.group_command import run_group_command
from objectselector.cli.index_command import run_index_command
from objectselector.cli.serve_command import HOST, editor_url, run_serve_command
from objectselector.settings.model import Settings

PROBE_TIMEOUT_SECONDS: Final = 0.5


def editor_running(port: int) -> bool:
    """Tells whether something on this computer already answers on the editor's port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(PROBE_TIMEOUT_SECONDS)
        return probe.connect_ex((HOST, port)) == 0


def run_start_command(settings: Settings, *, workers: int, port: int, expose: bool) -> int:
    """Takes a player from a double-click to the open editor: refreshes the catalog, then serves it.

    A second start while the editor runs opens the running one in the browser and leaves it as it is.
    """
    if editor_running(port):
        url = editor_url(port)
        print(messages.START_ALREADY_RUNNING.format(url=url), flush=True)
        webbrowser.open(url)
        return 0
    run_index_command(settings, workers=workers)
    run_group_command(settings, only_when_changed=True)
    print(messages.START_CLOSE_HINT, flush=True)
    return run_serve_command(settings, port=port, expose=expose, open_browser=True)
