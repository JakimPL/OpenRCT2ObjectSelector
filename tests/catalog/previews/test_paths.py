import numpy as np

from objectselector.catalog.details.model import FootpathDetails, SupportType
from objectselector.catalog.previews.paths import legacy_footpath_views, railings_views, surface_views
from objectselector.catalog.previews.source import BuiltView, PreviewSource
from objectselector.catalog.record import ViewRole
from objectselector.graphics.slots import ImageSlot
from objectselector.objects.types import ObjectType
from tests.fixtures.slots import value_of


def footpath(*, editor_only: bool, support_type: SupportType | None) -> FootpathDetails:
    return FootpathDetails(kind="footpath", is_queue=False, editor_only=editor_only, support_type=support_type)


def roles(views: tuple[BuiltView, ...]) -> list[ViewRole]:
    return [built.view.role for built in views]


def values(view: BuiltView) -> set[int]:
    return set(np.unique(view.sprite.pixels).tolist()) - {0}


def test_legacy_footpath_shows_path_beside_queue_then_its_parts(slots: tuple[ImageSlot, ...]) -> None:
    details = footpath(editor_only=False, support_type=SupportType.BOX)
    views = legacy_footpath_views(PreviewSource(object_type=ObjectType.FOOTPATH, slots=slots, details=details))
    assert roles(views) == [ViewRole.PREVIEW, ViewRole.PATH, ViewRole.QUEUE, ViewRole.RAILINGS]
    assert values(views[0]) == {value_of(71), value_of(72)}
    assert values(views[3]) == {value_of(109 + 22), value_of(109 + 49), value_of(74)}


def test_editor_only_footpath_reuses_the_path_as_its_queue(slots: tuple[ImageSlot, ...]) -> None:
    details = footpath(editor_only=True, support_type=SupportType.POLE)
    views = legacy_footpath_views(PreviewSource(object_type=ObjectType.FOOTPATH, slots=slots, details=details))
    assert roles(views) == [ViewRole.PREVIEW, ViewRole.PATH, ViewRole.RAILINGS]
    assert values(views[0]) == {value_of(71)}
    assert values(views[2]) == {value_of(109 + 35), value_of(109 + 5), value_of(74)}


def test_surface_preview_joins_three_path_pieces(slots: tuple[ImageSlot, ...]) -> None:
    details = footpath(editor_only=False, support_type=None)
    views = surface_views(PreviewSource(object_type=ObjectType.FOOTPATH_SURFACE, slots=slots, details=details))
    assert roles(views) == [ViewRole.PREVIEW, ViewRole.ICON]
    assert values(views[0]) == {value_of(4), value_of(17), value_of(9)}


def test_railings_preview_follows_the_support_type(slots: tuple[ImageSlot, ...]) -> None:
    pole = footpath(editor_only=False, support_type=SupportType.POLE)
    views = railings_views(PreviewSource(object_type=ObjectType.FOOTPATH_RAILINGS, slots=slots, details=pole))
    assert values(views[0]) == {value_of(37 + 35), value_of(37 + 5), value_of(2)}


def test_object_with_too_few_images_has_no_views(slots: tuple[ImageSlot, ...]) -> None:
    details = footpath(editor_only=False, support_type=SupportType.BOX)
    source = PreviewSource(object_type=ObjectType.FOOTPATH, slots=slots[:10], details=details)
    assert legacy_footpath_views(source) == ()
