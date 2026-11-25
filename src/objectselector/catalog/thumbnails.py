import io
from typing import Final

from objectselector.graphics.render import RemapColors, apply_remap, remap_table, render_sprite
from objectselector.graphics.sprite import Sprite

PREVIEW_COLORS: Final = RemapColors(primary_ramp=4, secondary_ramp=3, tertiary_ramp=17)
PREVIEW_TABLE: Final = remap_table(PREVIEW_COLORS)
PNG_FORMAT: Final = "PNG"


def first_visible(views: tuple[Sprite, ...]) -> Sprite | None:
    return next((sprite for sprite in views if not sprite.is_empty), None)


def render_png(sprite: Sprite) -> bytes:
    """Renders a sprite at native size with remappable areas in red, yellow and brown, like OpenRCT2's previews."""
    buffer = io.BytesIO()
    render_sprite(apply_remap(sprite, PREVIEW_TABLE)).save(buffer, format=PNG_FORMAT, optimize=True)
    return buffer.getvalue()


def thumbnail_png(views: tuple[Sprite, ...]) -> bytes | None:
    sprite = first_visible(views)
    return render_png(sprite) if sprite is not None else None
