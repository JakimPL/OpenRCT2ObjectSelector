from objectselector.catalog.details.model import FootpathDetails, SupportType
from objectselector.catalog.details.reading import legacy_details
from objectselector.formats.dat.reader import read_legacy_object
from tests.builders import dat_file, descriptor_bytes, image_table, string_table

FOOTPATH_TYPE = 5


def footpath_header(*, support_type: int, flags: int) -> bytes:
    return bytes(10) + bytes([support_type, flags]) + bytes(2)


def test_legacy_footpath_reads_supports_and_the_editor_flag() -> None:
    body = footpath_header(support_type=1, flags=1 << 2) + string_table({0: "Road"}) + image_table([])
    legacy = read_legacy_object(dat_file(descriptor_bytes(FOOTPATH_TYPE, "ROAD", 1), body))
    assert legacy_details(legacy) == FootpathDetails(
        kind="footpath", is_queue=False, editor_only=True, support_type=SupportType.POLE
    )
