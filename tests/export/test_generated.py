from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from objectselector.export.generated import GeneratedFile, GeneratedWriter


class TestWriterScenario:
    """Writes a file, leaves it while it is current, and replaces it after a change."""

    def test_missing_files_are_written_whole(self, tmp_path: Path) -> None:
        file = GeneratedFile(name="Village", path=tmp_path / "objects" / "village.parkobj", contents=b"one")
        writer = GeneratedWriter()
        assert writer.pending([file]) == ["Village"]
        assert writer.write([file]) == ["Village"]
        assert file.path.read_bytes() == b"one"
        assert not list(file.path.parent.glob("*.partial"))

    def test_current_files_stay_and_changed_ones_are_replaced(self, tmp_path: Path) -> None:
        file = GeneratedFile(name="Village", path=tmp_path / "village.parkobj", contents=b"one")
        writer = GeneratedWriter()
        writer.write([file])
        assert writer.write([file]) == []
        changed = GeneratedFile(name="Village", path=file.path, contents=b"two")
        assert writer.write([changed]) == ["Village"]
        assert file.path.read_bytes() == b"two"


def test_installs_at_the_same_time_write_once(tmp_path: Path) -> None:
    file = GeneratedFile(name="Village", path=tmp_path / "village.parkobj", contents=b"one")
    writer = GeneratedWriter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        written = list(pool.map(lambda _: writer.write([file]), range(8)))
    assert sum(len(names) for names in written) == 1
