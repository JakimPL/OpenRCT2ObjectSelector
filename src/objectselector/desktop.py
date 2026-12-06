import subprocess
import sys
from pathlib import Path

from objectselector.errors import NoFileManagerError


def reveal_command(path: Path) -> list[str]:
    """The command that opens the system file manager at ``path``: with the file selected on Windows and macOS,
    and at the file's folder on other systems."""
    if sys.platform == "win32":
        # Explorer misreads "/select,<path>" once Python quotes it for a path with spaces; apart, both parts survive.
        return ["explorer", "/select,", str(path)]
    if sys.platform == "darwin":
        return ["open", "-R", str(path)]
    return ["xdg-open", str(path.parent)]


def reveal(path: Path) -> None:
    """Shows ``path`` in the file manager of the computer running the editor.

    Raises:
        NoFileManagerError: the system has no program to open folders with.
    """
    command = reveal_command(path)
    try:
        subprocess.run(command, check=False)
    except FileNotFoundError as error:
        raise NoFileManagerError() from error
