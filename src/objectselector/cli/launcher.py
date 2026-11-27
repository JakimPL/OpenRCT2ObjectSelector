import multiprocessing
from collections.abc import Sequence

from objectselector import messages
from objectselector.cli.arguments import Command
from objectselector.cli.main import main


def launch(arguments: Sequence[str]) -> int:
    """Runs the bundled Windows app, where a double-click with no arguments starts the editor.

    A double-click opens a console window that closes as soon as the program ends, so after a failure the window
    waits for Enter to keep the message readable. Commands typed with arguments run as plain command-line calls.
    """
    multiprocessing.freeze_support()
    double_clicked = not arguments
    exit_code = 1
    try:
        exit_code = main([Command.START] if double_clicked else arguments)
    finally:
        if double_clicked and exit_code != 0:
            input(messages.PRESS_ENTER_TO_CLOSE)
    return exit_code
