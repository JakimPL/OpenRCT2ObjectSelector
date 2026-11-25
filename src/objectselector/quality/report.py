from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict

from objectselector import messages
from objectselector.catalog.details.model import RideDetails
from objectselector.catalog.record import LoadStatus, ObjectRecord, ViewRole
from objectselector.objects.rides import RideCategory
from objectselector.objects.types import ObjectType
from objectselector.quality.limits import ImageLimits, limits_for
from objectselector.quality.metrics import ImageMetrics

MAXIMUM_SCORE: Final = 100
ROTATING_TYPES: Final = frozenset({ObjectType.SMALL_SCENERY, ObjectType.LARGE_SCENERY})
PREVIEWED_TYPES: Final = frozenset(
    {
        ObjectType.RIDE,
        ObjectType.FOOTPATH,
        ObjectType.FOOTPATH_SURFACE,
        ObjectType.FOOTPATH_RAILINGS,
        ObjectType.TERRAIN_SURFACE,
        ObjectType.TERRAIN_EDGE,
        ObjectType.STATION,
        ObjectType.PARK_ENTRANCE,
    }
)
TRAIN_CATEGORIES: Final = frozenset({RideCategory.ROLLER_COASTER, RideCategory.TRANSPORT, RideCategory.WATER})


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
    NO_PREVIEW = "no_preview"
    MISSING_CAR_IMAGES = "missing_car_images"
    UNKNOWN_RIDE_TYPE = "unknown_ride_type"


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
    IssueCode.NO_PREVIEW: (Severity.MINOR, messages.ISSUE_NO_PREVIEW),
    IssueCode.MISSING_CAR_IMAGES: (Severity.MAJOR, messages.ISSUE_MISSING_CAR_IMAGES),
    IssueCode.UNKNOWN_RIDE_TYPE: (Severity.MAJOR, messages.ISSUE_UNKNOWN_RIDE_TYPE),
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


def ride_issues(record: ObjectRecord, details: RideDetails) -> list[IssueCode]:
    """Flags rides the game cannot place and trains whose image table ends before their car pictures do.

    Stalls and flat rides routinely declare more car pictures than they store, so only rides that run trains
    on a track are held to the count.
    """
    issues: list[IssueCode] = []
    if not details.ride_types:
        issues.append(IssueCode.UNKNOWN_RIDE_TYPE)
    if details.category in TRAIN_CATEGORIES and details.expected_images > record.image_count:
        issues.append(IssueCode.MISSING_CAR_IMAGES)
    return issues


def type_issues(record: ObjectRecord) -> list[IssueCode]:
    if record.status != LoadStatus.OK:
        return []
    issues = ride_issues(record, record.details) if isinstance(record.details, RideDetails) else []
    has_preview = any(view.role == ViewRole.PREVIEW for view in record.views)
    if record.object_type in PREVIEWED_TYPES and not has_preview:
        issues.append(IssueCode.NO_PREVIEW)
    return issues


def image_issues(record: ObjectRecord, metrics: ImageMetrics, limits: ImageLimits) -> list[IssueCode]:
    """Flags measurements beyond what OpenRCT2's own objects of the same type reach."""
    rotating = record.object_type in ROTATING_TYPES and record.traits.is_rotatable
    checks = (
        (rotating and metrics.visible_views < metrics.view_count, IssueCode.MISSING_VIEWS),
        (rotating and metrics.identical_views, IssueCode.SAME_IN_EVERY_ROTATION),
        (metrics.opaque_pixels < limits.tiny_pixels, IssueCode.TINY),
        (metrics.stray_pixel_rate > limits.stray_pixel_rate, IssueCode.STRAY_PIXELS),
        (metrics.animated_color_rate > limits.animated_color_rate, IssueCode.FLICKERING_COLORS),
        (
            metrics.opaque_pixels >= limits.noise_minimum_pixels
            and (metrics.shade_roughness > limits.shade_roughness or metrics.speckle_rate > limits.speckle_rate),
            IssueCode.NOISY,
        ),
    )
    return [issue for failed, issue in checks if failed]


def evaluate(record: ObjectRecord, metrics: ImageMetrics | None) -> QualityReport:
    issues = record_issues(record) + type_issues(record)
    limits = limits_for(record.object_type)
    if metrics is not None and limits is not None:
        issues += image_issues(record, metrics, limits)
    return QualityReport(issues=tuple(issues), metrics=metrics)
