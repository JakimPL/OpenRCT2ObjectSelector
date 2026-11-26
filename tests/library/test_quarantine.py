import shutil
from pathlib import Path

import pytest

from objectselector.errors import OutsideObjectFolderError
from objectselector.library.quarantine import quarantine


@pytest.fixture
def folders(tmp_path: Path) -> tuple[Path, Path]:
    """An object folder holding two files, one inside a pack, and an empty quarantine folder beside it."""
    objects = tmp_path / "object"
    (objects / "pack").mkdir(parents=True)
    (objects / "WALL.DAT").write_bytes(b"wall")
    (objects / "pack" / "tower.parkobj").write_bytes(b"tower")
    return objects, tmp_path / "object_quarantine"


class TestQuarantineScenario:
    """Files leave the object folder for the quarantine folder, keeping their folders, all or none."""

    def test_files_keep_their_folders(self, folders: tuple[Path, Path]) -> None:
        objects, kept = folders
        paths = [objects / "WALL.DAT", objects / "pack" / "tower.parkobj"]
        moved = quarantine(paths, object_directory=objects, quarantine_directory=kept)
        assert moved == {paths[0]: kept / "WALL.DAT", paths[1]: kept / "pack" / "tower.parkobj"}
        assert (kept / "pack" / "tower.parkobj").read_bytes() == b"tower"
        assert not paths[0].exists() and not paths[1].exists()

    def test_a_taken_name_gets_a_number(self, folders: tuple[Path, Path]) -> None:
        objects, kept = folders
        kept.mkdir()
        (kept / "WALL.DAT").write_bytes(b"older")
        (kept / "WALL (2).DAT").write_bytes(b"older still")
        moved = quarantine([objects / "WALL.DAT"], object_directory=objects, quarantine_directory=kept)
        assert moved[objects / "WALL.DAT"] == kept / "WALL (3).DAT"
        assert (kept / "WALL.DAT").read_bytes() == b"older"

    def test_a_failed_move_puts_everything_back(
        self, folders: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        objects, kept = folders
        real_move = shutil.move
        calls: list[Path] = []

        def failing_move(source: Path, target: Path) -> None:
            calls.append(Path(source))
            if Path(source).name == "tower.parkobj" and len(calls) == 2:
                raise PermissionError(source)
            real_move(source, target)

        monkeypatch.setattr(shutil, "move", failing_move)
        paths = [objects / "WALL.DAT", objects / "pack" / "tower.parkobj"]
        with pytest.raises(PermissionError):
            quarantine(paths, object_directory=objects, quarantine_directory=kept)
        assert (objects / "WALL.DAT").read_bytes() == b"wall"
        assert (objects / "pack" / "tower.parkobj").read_bytes() == b"tower"

    def test_files_outside_the_object_folder_stay(self, folders: tuple[Path, Path], tmp_path: Path) -> None:
        objects, kept = folders
        outside = tmp_path / "elsewhere.dat"
        outside.write_bytes(b"x")
        with pytest.raises(OutsideObjectFolderError):
            quarantine([objects / "WALL.DAT", outside], object_directory=objects, quarantine_directory=kept)
        assert (objects / "WALL.DAT").exists() and outside.exists()
