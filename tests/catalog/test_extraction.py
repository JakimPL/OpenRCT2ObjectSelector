from dataclasses import dataclass
from pathlib import Path

import pytest
from pydantic import JsonValue

from objectselector.catalog.discovery import ObjectSource, discover_objects
from objectselector.catalog.extraction import clean_text, exported_theme, extract, original_name
from objectselector.catalog.record import ExportedTheme, FileFormat, LoadStatus, SourceKind
from objectselector.formats.parkobj.manifest import ParkObjectManifest
from objectselector.formats.parkobj.sources import ImageSourceLibrary
from objectselector.objects.types import ObjectType
from objectselector.settings.model import Settings


@pytest.fixture
def library(settings: Settings) -> ImageSourceLibrary:
    return ImageSourceLibrary(
        g1_file=settings.rct2.graphics_file,
        csg_files=None,
        legacy_object_directory=settings.rct2.object_data_directory,
    )


@pytest.fixture
def sources(settings: Settings) -> dict[str, ObjectSource]:
    found = discover_objects(
        custom_directory=settings.openrct2.object_directory,
        built_in_directory=settings.openrct2.vanilla_object_directory,
    )
    return {source.path.name: source for source in found}


def test_discovery_finds_object_files_by_source(sources: dict[str, ObjectSource]) -> None:
    assert set(sources) == {"TREE1.DAT", "BROKEN.DAT", "fence.parkobj", "scgtrees.json"}
    assert sources["scgtrees.json"].source == SourceKind.BUILT_IN
    assert sources["fence.parkobj"].file_format == FileFormat.PARKOBJ


def test_discovery_of_missing_folder_is_empty(tmp_path: Path) -> None:
    assert not discover_objects(custom_directory=tmp_path / "a", built_in_directory=tmp_path / "b")


def test_legacy_object_record(sources: dict[str, ObjectSource], library: ImageSourceLibrary) -> None:
    extraction = extract(sources["TREE1.DAT"], library)
    record = extraction.record
    assert record.status == LoadStatus.OK
    assert record.object_type == ObjectType.SMALL_SCENERY
    assert record.name == "TREE1 tree"
    assert record.scenery_group == "SCGTREES"
    assert record.legacy_identifier == "TREE1"
    assert record.traits.is_rotatable and record.traits.has_primary_colour
    assert record.traits.height == 40
    assert len(extraction.views) == 4


def test_json_object_record(sources: dict[str, ObjectSource], library: ImageSourceLibrary) -> None:
    record = extract(sources["fence.parkobj"], library).record
    assert record.object_type == ObjectType.WALL
    assert record.authors == ("Someone",)
    assert record.legacy_identifier == "FENCE1"
    assert record.traits.has_primary_colour and record.traits.is_rotatable
    assert record.reference is not None and record.reference.key == "json:a.scenery_wall.fence"


def test_scenery_group_members(sources: dict[str, ObjectSource], library: ImageSourceLibrary) -> None:
    extraction = extract(sources["scgtrees.json"], library)
    assert extraction.record.group_members == ("TREE1", "a.scenery_wall.fence")
    assert len(extraction.views) == 1


def test_unreadable_file_becomes_a_broken_record(sources: dict[str, ObjectSource], library: ImageSourceLibrary) -> None:
    extraction = extract(sources["BROKEN.DAT"], library)
    assert extraction.record.status == LoadStatus.BROKEN
    assert extraction.record.problem
    assert extraction.views == ()


@pytest.mark.parametrize(("raw", "expected"), [(None, None), ("  A\x01\x02 B� ", "A B"), ("\x01", None)])
def test_clean_text(raw: str | None, expected: str | None) -> None:
    assert clean_text(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"), [(None, None), ("broken", None), ("1|NAME    |2", "NAME"), ("1| |2", None)]
)
def test_original_name(raw: str | None, expected: str | None) -> None:
    assert original_name(raw) == expected


@dataclass(frozen=True)
class ExportedCase:
    manifest: dict[str, JsonValue]
    expected: ExportedTheme | None


EXPORTED_ID = f"objectselector.scenery_group.{'ab' * 16}"


@pytest.mark.parametrize(
    "case",
    [
        ExportedCase(
            manifest={"id": EXPORTED_ID, "objectSelector": {"format": 1, "theme": "ab" * 16, "icon": "a.b.c"}},
            expected=ExportedTheme(token="ab" * 16, icon="a.b.c"),
        ),
        ExportedCase(manifest={"id": EXPORTED_ID}, expected=ExportedTheme(token="ab" * 16, icon=None)),
        ExportedCase(manifest={"id": EXPORTED_ID, "objectSelector": {"theme": "cd" * 16}}, expected=None),
        ExportedCase(manifest={"id": "rct2.scenery_group.scgtrees"}, expected=None),
        ExportedCase(manifest={"id": "objectselector.scenery_group.short"}, expected=None),
    ],
)
def test_groups_the_selector_exported_are_recognized(case: ExportedCase) -> None:
    manifest = ParkObjectManifest.model_validate({"objectType": "scenery_group", **case.manifest})
    assert exported_theme(manifest) == case.expected
