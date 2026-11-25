from typing import Final

from objectselector.catalog.previews.source import BuiltView, PreviewSource, built, visible
from objectselector.catalog.record import ViewRole
from objectselector.graphics.canvas import Placement, compose

STATION_FRONT_OFFSET: Final = 4
ENTRANCE_LEFT: Final = 1
ENTRANCE_MIDDLE: Final = 0
ENTRANCE_RIGHT: Final = 2


def station_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    """Draws a station entrance, back part then front part; an odd image count means image 0 is an icon."""
    icon_count = len(source.slots) % 2
    back = icon_count
    preview = compose(
        (Placement(source.sprite(back), 0, 0), Placement(source.sprite(back + STATION_FRONT_OFFSET), 0, 0)), None
    )
    icons = (built(ViewRole.ICON, source.sprite(0)),) if icon_count else ()
    return visible((built(ViewRole.PREVIEW, preview), *icons))


def park_entrance_views(source: PreviewSource) -> tuple[BuiltView, ...]:
    """Assembles the three pieces of a park entrance side by side, as OpenRCT2's preview does."""
    preview = compose(
        (
            Placement(source.sprite(ENTRANCE_LEFT), -32, 14),
            Placement(source.sprite(ENTRANCE_MIDDLE), 0, 28),
            Placement(source.sprite(ENTRANCE_RIGHT), 32, 44),
        ),
        None,
    )
    return visible((built(ViewRole.PREVIEW, preview),))
