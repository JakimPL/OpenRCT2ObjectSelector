from typing import Final

from objectselector.catalog.details.model import FootpathDetails, SupportType
from objectselector.catalog.previews.source import BuiltView, PreviewSource, built, visible
from objectselector.catalog.record import ViewRole
from objectselector.graphics.canvas import Placement, compose
from objectselector.graphics.sprite import Sprite

LEGACY_PATH_PREVIEW: Final = 71
LEGACY_QUEUE_PREVIEW: Final = 72
LEGACY_RAILINGS: Final = 73
LEGACY_BRIDGE: Final = 109
ICON: Final = 0
SURFACE_BASE: Final = 1
RAILINGS_BASE: Final = 1
RAILINGS_BRIDGE: Final = 37


def support_type(source: PreviewSource) -> SupportType:
    details = source.details
    if isinstance(details, FootpathDetails) and details.support_type is not None:
        return details.support_type
    return SupportType.BOX


def railings_preview(source: PreviewSource, *, bridge: int, railings: int) -> Sprite:
    """Draws a raised piece of path with its supports and railings, following OpenRCT2's railings preview."""
    fence = source.sprite(railings + 1)
    if support_type(source) == SupportType.POLE:
        pole = source.sprite(bridge + 35)
        return compose(
            (
                Placement(pole, -8, 8),
                Placement(pole, 8, 16),
                Placement(pole, -8, 24),
                Placement(pole, 8, 32),
                Placement(source.sprite(bridge + 5), 0, -17),
                Placement(fence, 4, -14),
                Placement(fence, 27, -2),
            ),
            None,
        )
    return compose(
        (
            Placement(source.sprite(bridge + 22), 0, 16),
            Placement(source.sprite(bridge + 49), 0, -17),
            Placement(fence, 4, -14),
            Placement(fence, 27, -3),
        ),
        None,
    )


def legacy_footpath_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    """Shows a legacy footpath as the game does, path beside queue, then each of its three parts."""
    details = source.details
    editor_only = isinstance(details, FootpathDetails) and details.editor_only
    path = source.sprite(LEGACY_PATH_PREVIEW)
    queue = path if editor_only else source.sprite(LEGACY_QUEUE_PREVIEW)
    preview = compose((Placement(path, -49, -17), Placement(queue, 4, -17)), None)
    parts = (
        built(ViewRole.PREVIEW, preview),
        built(ViewRole.PATH, path),
        built(ViewRole.RAILINGS, railings_preview(source, bridge=LEGACY_BRIDGE, railings=LEGACY_RAILINGS)),
    )
    return visible(parts if editor_only else (*parts[:2], built(ViewRole.QUEUE, queue), parts[2]))


def surface_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    preview = compose(
        (
            Placement(source.sprite(SURFACE_BASE + 3), 0, 0),
            Placement(source.sprite(SURFACE_BASE + 16), 32, -16),
            Placement(source.sprite(SURFACE_BASE + 8), 32, 16),
        ),
        None,
    )
    return visible((built(ViewRole.PREVIEW, preview), built(ViewRole.ICON, source.sprite(ICON))))


def railings_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    preview = railings_preview(source, bridge=RAILINGS_BRIDGE, railings=RAILINGS_BASE)
    return visible((built(ViewRole.PREVIEW, preview), built(ViewRole.ICON, source.sprite(ICON))))
