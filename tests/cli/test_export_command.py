from pathlib import Path

import pytest

from objectselector.cli.main import main
from objectselector.formats.park.container import ParkContainer, write_park
from tests.builders import descriptor_bytes


def test_export_writes_into_the_landscape_folder(
    user_directory: Path, container: ParkContainer, capsys: pytest.CaptureFixture[str]
) -> None:
    landscapes = user_directory / "landscape"
    landscapes.mkdir()
    (landscapes / "Empty.park").write_bytes(write_park(container))
    object_file = user_directory / "TREE1.DAT"
    object_file.write_bytes(descriptor_bytes(0x01, "TREE1", 9))
    list_file = user_directory / "list.txt"
    list_file.write_text(f"{object_file}\n\n", encoding="utf-8")
    arguments = ["--user-directory", str(user_directory), "export", "--output", "Mine", "--list", str(list_file)]
    assert main(arguments) == 0
    assert (landscapes / "Mine.park").is_file()
    assert "added 1 objects" in capsys.readouterr().out
