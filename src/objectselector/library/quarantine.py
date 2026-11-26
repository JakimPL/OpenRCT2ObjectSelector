import shutil
from pathlib import Path

from objectselector.errors import OutsideObjectFolderError


def free_target(path: Path) -> Path:
    """``path``, or the first ``name (2).ext``, ``name (3).ext``… beside it that is still free."""
    target = path
    number = 2
    while target.exists():
        target = path.with_name(f"{path.stem} ({number}){path.suffix}")
        number += 1
    return target


def quarantine(paths: list[Path], *, object_directory: Path, quarantine_directory: Path) -> dict[Path, Path]:
    """Moves object files into the quarantine folder, keeping their folders, and returns where each one went.

    Either every file moves or none does: when one move fails, the files already moved go back first.

    Raises:
        OutsideObjectFolderError: a path lies outside the object folder; nothing has moved then.
    """
    for path in paths:
        if not path.is_relative_to(object_directory):
            raise OutsideObjectFolderError(path)
    moved: dict[Path, Path] = {}
    try:
        for path in paths:
            target = free_target(quarantine_directory / path.relative_to(object_directory))
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(path, target)
            moved[path] = target
    except OSError:
        for source, target in moved.items():
            shutil.move(target, source)
        raise
    return moved
