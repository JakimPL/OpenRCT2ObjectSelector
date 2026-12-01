import pytest

from objectselector.catalog.record import NO_TRAITS, FileFormat, FileStamp, LoadStatus, ObjectRecord, SourceKind
from objectselector.objects.types import ObjectType
from objectselector.quality.metrics import ImageMetrics
from objectselector.quality.report import IssueCode, evaluate

CLEAN = ImageMetrics(
    opaque_pixels=900,
    distinct_colors=30,
    distinct_ramps=5,
    ramp_switch_rate=0.3,
    shade_roughness=1.0,
    speckle_rate=0.4,
    stray_pixel_rate=0.0,
    animated_color_rate=0.0,
    visible_views=4,
    view_count=4,
    identical_views=False,
)


@pytest.fixture
def record() -> ObjectRecord:
    return ObjectRecord(
        stamp=FileStamp(path="TREE1.DAT", size=1, modified=0.0),
        source=SourceKind.CUSTOM,
        file_format=FileFormat.DAT,
        status=LoadStatus.OK,
        problem=None,
        object_type=ObjectType.SMALL_SCENERY,
        reference=None,
        name="Tree",
        authors=(),
        scenery_group=None,
        group_members=(),
        exported_theme=None,
        legacy_identifier="TREE1",
        image_count=4,
        traits=NO_TRAITS.model_copy(update={"is_rotatable": True}),
        details=None,
        views=(),
        parts=(),
    )


def test_clean_object_scores_full_marks(record: ObjectRecord) -> None:
    report = evaluate(record, CLEAN)
    assert report.issues == ()
    assert report.score == 100


def test_image_problems_lower_the_score(record: ObjectRecord) -> None:
    metrics = CLEAN.model_copy(
        update={
            "visible_views": 2,
            "identical_views": True,
            "stray_pixel_rate": 0.1,
            "animated_color_rate": 0.5,
            "speckle_rate": 0.9,
        }
    )
    report = evaluate(record, metrics)
    assert set(report.issues) == {
        IssueCode.MISSING_VIEWS,
        IssueCode.SAME_IN_EVERY_ROTATION,
        IssueCode.STRAY_PIXELS,
        IssueCode.FLICKERING_COLORS,
        IssueCode.NOISY,
    }
    assert report.score == 100 - 30 - 10 - 10 - 10


def test_small_sprites_are_tiny_but_not_noisy(record: ObjectRecord) -> None:
    report = evaluate(record, CLEAN.model_copy(update={"opaque_pixels": 10, "speckle_rate": 1.0}))
    assert report.issues == (IssueCode.TINY,)


def test_unreadable_files_score_zero(record: ObjectRecord) -> None:
    broken = record.model_copy(update={"status": LoadStatus.BROKEN, "problem": "bad"})
    report = evaluate(broken, None)
    assert report.issues == (IssueCode.UNREADABLE,)
    assert report.score == 0


def test_record_problems_are_reported(record: ObjectRecord) -> None:
    report = evaluate(record.model_copy(update={"problem": "missing", "name": None}), None)
    assert set(report.issues) == {IssueCode.MISSING_IMAGES, IssueCode.NO_NAME}
    unsupported = evaluate(record.model_copy(update={"status": LoadStatus.UNSUPPORTED}), None)
    assert unsupported.issues == (IssueCode.UNSUPPORTED,)
