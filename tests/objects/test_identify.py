import json
import zipfile
from pathlib import Path

from objectselector.objects.identify import reference_for_file
from objectselector.objects.reference import JsonReference, LegacyReference
from objectselector.objects.types import ObjectType
from tests.builders import descriptor_bytes


def test_legacy_files_use_their_descriptor(tmp_path: Path) -> None:
    path = tmp_path / "TREE1.DAT"
    path.write_bytes(descriptor_bytes(0x01, "TREE1", 9) + bytes(5))
    reference = reference_for_file(path)
    assert isinstance(reference, LegacyReference)
    assert reference.key == "dat:00000001|TREE1   |00000009"
    assert reference.object_type == ObjectType.SMALL_SCENERY


def test_json_objects_use_their_identifier(tmp_path: Path) -> None:
    path = tmp_path / "bench.parkobj"
    manifest = {"id": "a.scenery_small.bench", "objectType": "scenery_small", "version": "1.2"}
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("object.json", json.dumps(manifest))
    assert reference_for_file(path) == JsonReference(
        object_type=ObjectType.SMALL_SCENERY, identifier="a.scenery_small.bench", version="1.2.0"
    )


def test_plain_json_objects_are_identified(tmp_path: Path) -> None:
    path = tmp_path / "water.json"
    path.write_text(json.dumps({"id": "rct2.water.wtrcyan", "objectType": "water"}), encoding="utf-8")
    assert reference_for_file(path).key == "json:rct2.water.wtrcyan"
