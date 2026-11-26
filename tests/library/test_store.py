from datetime import UTC, datetime
from pathlib import Path

from objectselector.library.model import Removal, RemovedFile
from objectselector.library.pruning import still_removed
from objectselector.library.store import LibraryStore
from objectselector.objects.types import ObjectType

REMOVED_AT = datetime(2026, 11, 26, 12, 30, tzinfo=UTC)


def removal(key: str, *paths: Path) -> Removal:
    return Removal(
        key=key,
        name=f"{key} name",
        object_type=ObjectType.WALL,
        removed_at=REMOVED_AT,
        files=tuple(RemovedFile(path=str(path), quarantined=f"{path}.kept", identity=key) for path in paths),
    )


def test_removals_are_read_back_in_order(library: LibraryStore, tmp_path: Path) -> None:
    first = removal("json:a.scenery_wall.red", tmp_path / "red.parkobj", tmp_path / "copy" / "red.parkobj")
    second = removal("json:a.scenery_wall.blue", tmp_path / "blue.parkobj")
    library.record([first])
    library.record([second])
    assert library.removals() == [first, second]


def test_an_object_back_in_the_folder_is_no_longer_removed(tmp_path: Path) -> None:
    gone = removal("json:a.scenery_wall.red", tmp_path / "red.parkobj")
    returned = removal("json:a.scenery_wall.blue", tmp_path / "blue.parkobj")
    (tmp_path / "blue.parkobj").write_bytes(b"downloaded again")
    assert still_removed([gone, returned]) == {"json:a.scenery_wall.red"}
