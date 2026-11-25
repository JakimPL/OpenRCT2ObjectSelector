from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector import messages
from objectselector.catalog.record import LoadStatus, ObjectRecord
from objectselector.objects.types import ObjectType
from objectselector.quality.metrics import ImageMetrics

MAXIMUM_SCORE: Final = 100
TINY_SPRITE_PIXELS: Final = 20
STRAY_PIXEL_LIMIT: Final = 0.03
ANIMATED_COLOR_LIMIT: Final = 0.2
NOISE_MINIMUM_PIXELS: Final = 200
ROUGHNESS_LIMIT: Final = 2.6
SPECKLE_LIMIT: Final = 0.8
ROTATING_TYPES: Final = frozenset({ObjectType.SMALL_SCENERY, ObjectType.LARGE_SCENERY})


class Severity(StrEnum):
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    NOTE = "note"


PENALTIES: Final[dict[Severity, int]] = {
    Severity.CRITICAL: 100,
    Severity.MAJOR: 30,
    Severity.MINOR: 10,
    Severity.NOTE: 0,
}


class IssueCode(StrEnum):
    UNREADABLE = "unreadable"
    UNSUPPORTED = "unsupported"
    MISSING_IMAGES = "missing_images"
    MISSING_VIEWS = "missing_views"
    SAME_IN_EVERY_ROTATION = "same_in_every_rotation"
    TINY = "tiny"
    STRAY_PIXELS = "stray_pixels"
    FLICKERING_COLORS = "flickering_colors"
    NOISY = "noisy"
    NO_NAME = "no_name"


ISSUES: Final[dict[IssueCode, tuple[Severity, str]]] = {
    IssueCode.UNREADABLE: (Severity.CRITICAL, messages.ISSUE_UNREADABLE),
    IssueCode.UNSUPPORTED: (Severity.CRITICAL, messages.ISSUE_UNSUPPORTED),
    IssueCode.MISSING_IMAGES: (Severity.MAJOR, messages.ISSUE_MISSING_IMAGES),
    IssueCode.MISSING_VIEWS: (Severity.MAJOR, messages.ISSUE_MISSING_VIEWS),
    IssueCode.SAME_IN_EVERY_ROTATION: (Severity.NOTE, messages.ISSUE_SAME_IN_EVERY_ROTATION),
    IssueCode.TINY: (Severity.MINOR, messages.ISSUE_TINY),
    IssueCode.STRAY_PIXELS: (Severity.MINOR, messages.ISSUE_STRAY_PIXELS),
    IssueCode.FLICKERING_COLORS: (Severity.MINOR, messages.ISSUE_FLICKERING_COLORS),
    IssueCode.NOISY: (Severity.MINOR, messages.ISSUE_NOISY),
    IssueCode.NO_NAME: (Severity.MINOR, messages.ISSUE_NO_NAME),
}


class QualityReport(BaseModel):
    """Problems found in one object, with a score that starts at 100 and drops with each problem's severity."""

    model_config = ConfigDict(frozen=True)

    issues: tuple[IssueCode, ...]
    metrics: ImageMetrics | None

    @property
    def score(self) -> int:
        penalty = sum(PENALTIES[ISSUES[issue][0]] for issue in self.issues)
        return max(0, MAXIMUM_SCORE - penalty)


def record_issues(record: ObjectRecord) -> list[IssueCode]:
    issues: list[IssueCode] = []
    if record.status == LoadStatus.BROKEN:
        issues.append(IssueCode.UNREADABLE)
    if record.status == LoadStatus.UNSUPPORTED:
        issues.append(IssueCode.UNSUPPORTED)
    if record.problem is not None and record.status == LoadStatus.OK:
        issues.append(IssueCode.MISSING_IMAGES)
    if record.status == LoadStatus.OK and record.name is None:
        issues.append(IssueCode.NO_NAME)
    return issues


def image_issues(record: ObjectRecord, metrics: ImageMetrics) -> list[IssueCode]:
    """Flags measurements beyond what OpenRCT2's own objects reach.

    The limits sit just above the 99th percentile of the built-in scenery, so the original art rarely trips them.
    Graininess needs a few hundred pixels to judge, since thin sprites have few same-color neighbors.
    """
    rotating = record.object_type in ROTATING_TYPES and record.traits.is_rotatable
    checks = (
        (rotating and metrics.visible_views < metrics.view_count, IssueCode.MISSING_VIEWS),
        (rotating and metrics.identical_views, IssueCode.SAME_IN_EVERY_ROTATION),
        (metrics.opaque_pixels < TINY_SPRITE_PIXELS, IssueCode.TINY),
        (metrics.stray_pixel_rate > STRAY_PIXEL_LIMIT, IssueCode.STRAY_PIXELS),
        (metrics.animated_color_rate > ANIMATED_COLOR_LIMIT, IssueCode.FLICKERING_COLORS),
        (
            metrics.opaque_pixels >= NOISE_MINIMUM_PIXELS
            and (metrics.shade_roughness > ROUGHNESS_LIMIT or metrics.speckle_rate > SPECKLE_LIMIT),
            IssueCode.NOISY,
        ),
    )
    return [issue for failed, issue in checks if failed]


def evaluate(record: ObjectRecord, metrics: ImageMetrics | None) -> QualityReport:
    issues = record_issues(record)
    if metrics is not None:
        issues += image_issues(record, metrics)
    return QualityReport(issues=tuple(issues), metrics=metrics)
