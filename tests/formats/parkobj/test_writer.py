import io
import zipfile

from objectselector.formats.parkobj.writer import MANIFEST_NAME, write_park_object

MANIFEST = b'{"id": "a.b.c", "objectType": "scenery_group"}'


def test_the_archive_holds_the_manifest_and_files() -> None:
    data = write_park_object(MANIFEST, {"images.dat": b"\x01\x02"})
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert sorted(archive.namelist()) == ["images.dat", MANIFEST_NAME]
        assert archive.read(MANIFEST_NAME) == MANIFEST


def test_the_same_object_always_gives_the_same_bytes() -> None:
    first = write_park_object(MANIFEST, {"b.dat": b"b", "a.dat": b"a"})
    second = write_park_object(MANIFEST, {"a.dat": b"a", "b.dat": b"b"})
    assert first == second
    assert write_park_object(MANIFEST, {"a.dat": b"changed"}) != write_park_object(MANIFEST, {"a.dat": b"a"})
