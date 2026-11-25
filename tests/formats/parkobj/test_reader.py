import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from pydantic import JsonValue

from objectselector.errors import ImageReferenceError, MissingImageSourceError, ObjectFormatError
from objectselector.formats.parkobj.reader import read_park_object_file
from objectselector.formats.parkobj.sources import ImageSourceLibrary
from objectselector.graphics.palette import STANDARD_PALETTE
from tests.builders import ELEMENT, RawImage, dat_file, descriptor_bytes, raw_image_table, string_table

G1_IMAGE = RawImage(width=1, height=1, pixels=bytes([40]), x_offset=0, y_offset=0)
LEGACY_IMAGE = RawImage(width=1, height=1, pixels=bytes([41]), x_offset=0, y_offset=0)
ARCHIVE_IMAGE = RawImage(width=1, height=1, pixels=bytes([42]), x_offset=5, y_offset=6)


def png_bytes(index: int) -> bytes:
    red, green, blue = (int(channel) for channel in STANDARD_PALETTE[index])
    buffer = io.BytesIO()
    Image.fromarray(np.array([[[red, green, blue, 255]]], dtype=np.uint8), mode="RGBA").save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def library(tmp_path: Path) -> ImageSourceLibrary:
    g1_file = tmp_path / "g1.dat"
    g1_file.write_bytes(raw_image_table([G1_IMAGE]))
    object_data = tmp_path / "ObjData"
    object_data.mkdir()
    body = bytes(0x0E) + string_table({0: "Path"}) + raw_image_table([LEGACY_IMAGE])
    (object_data / "TARMAC.DAT").write_bytes(dat_file(descriptor_bytes(0x05, "TARMAC", 0), body))
    csg_index = tmp_path / "CSG1I.DAT"
    csg_index.write_bytes(ELEMENT.pack(0, 1, 1, 0, 0, 1, 0))
    csg_data = tmp_path / "CSG1.DAT"
    csg_data.write_bytes(bytes([43]))
    return ImageSourceLibrary(g1_file=g1_file, csg_files=(csg_index, csg_data), legacy_object_directory=object_data)


def write_parkobj(path: Path, manifest: dict[str, JsonValue], files: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("object.json", json.dumps(manifest))
        for name, data in files.items():
            archive.writestr(name, data)
    return path


def test_reads_every_kind_of_image_reference(tmp_path: Path, library: ImageSourceLibrary) -> None:
    manifest: dict[str, JsonValue] = {
        "id": "test.scenery_small.thing",
        "objectType": "scenery_small",
        "images": [
            {"path": "images/0.png", "x": -3, "y": -4},
            "$LGX:images.dat[0]",
            "$G1[0]",
            "$RCT2:OBJDATA/tarmac.dat[0]",
            "$CSG[0]",
            {"gx": "$LGX:images.dat[0]", "x": 9},
            "",
        ],
    }
    path = write_parkobj(
        tmp_path / "thing.parkobj",
        manifest,
        {"images/0.png": png_bytes(30), "images.dat": raw_image_table([ARCHIVE_IMAGE])},
    )
    park_object = read_park_object_file(path, library)
    sprites = [slot.load() for slot in park_object.images]
    assert [int(sprite.pixels[0, 0]) for sprite in sprites[:5]] == [30, 42, 40, 41, 43]
    assert (sprites[0].x_offset, sprites[0].y_offset) == (-3, -4)
    assert (sprites[5].x_offset, sprites[5].y_offset) == (9, 6)
    assert sprites[6].is_empty
    assert park_object.problems == ()


def test_missing_legacy_source_becomes_placeholders(tmp_path: Path, library: ImageSourceLibrary) -> None:
    manifest: dict[str, JsonValue] = {
        "id": "a.b.c",
        "objectType": "scenery_small",
        "images": ["$RCT2:OBJDATA/NOPE.DAT[0..1]"],
    }
    park_object = read_park_object_file(write_parkobj(tmp_path / "a.parkobj", manifest, {}), library)
    assert [slot.load().is_empty for slot in park_object.images] == [True, True]
    assert len(park_object.problems) == 1


def test_missing_png_fails_when_loaded(tmp_path: Path, library: ImageSourceLibrary) -> None:
    manifest: dict[str, JsonValue] = {"id": "a.b.c", "objectType": "scenery_small", "images": [{"path": "gone.png"}]}
    park_object = read_park_object_file(write_parkobj(tmp_path / "a.parkobj", manifest, {}), library)
    with pytest.raises(MissingImageSourceError):
        park_object.images[0].load()


def test_unreadable_png_raises(tmp_path: Path, library: ImageSourceLibrary) -> None:
    manifest: dict[str, JsonValue] = {"id": "a.b.c", "objectType": "scenery_small", "images": ["bad.png"]}
    path = write_parkobj(tmp_path / "a.parkobj", manifest, {"bad.png": b"not a picture"})
    with pytest.raises(ImageReferenceError):
        read_park_object_file(path, library).images[0].load()


def test_reads_plain_json_objects(tmp_path: Path, library: ImageSourceLibrary) -> None:
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "a.png").write_bytes(png_bytes(25))
    manifest: dict[str, JsonValue] = {"id": "rct2.water.wtrcyan", "objectType": "water", "images": ["images/a.png"]}
    (tmp_path / "water.json").write_text(json.dumps(manifest), encoding="utf-8")
    park_object = read_park_object_file(tmp_path / "water.json", library)
    assert int(park_object.images[0].load().pixels[0, 0]) == 25


@pytest.mark.parametrize("content", [b"not a zip", None])
def test_broken_objects_raise(tmp_path: Path, library: ImageSourceLibrary, content: bytes | None) -> None:
    path = tmp_path / "broken.parkobj"
    if content is None:
        write_parkobj(path, {"id": "a.b.c", "objectType": "not_a_type"}, {})
    else:
        path.write_bytes(content)
    with pytest.raises(ObjectFormatError):
        read_park_object_file(path, library)


def test_library_without_csg_reports_missing_source(tmp_path: Path) -> None:
    library = ImageSourceLibrary(g1_file=tmp_path / "g1.dat", csg_files=None, legacy_object_directory=tmp_path / "none")
    manifest: dict[str, JsonValue] = {"id": "a.b.c", "objectType": "scenery_small", "images": ["$CSG[0]"]}
    park_object = read_park_object_file(write_parkobj(tmp_path / "a.parkobj", manifest, {}), library)
    assert park_object.problems
