from collections.abc import Callable
from dataclasses import dataclass

from objectselector.catalog.details.model import ObjectDetails
from objectselector.catalog.record import ObjectView, ViewRole
from objectselector.graphics.slots import ImageSlot
from objectselector.graphics.sprite import Sprite, empty_sprite
from objectselector.objects.types import ObjectType


@dataclass(frozen=True)
class PreviewSource:
    """What a preview builder works from: the object's image table and the facts read from its file."""

    object_type: ObjectType
    slots: tuple[ImageSlot, ...]
    details: ObjectDetails | None

    def sprite(self, index: int) -> Sprite:
        """Loads one image of the table; indices past its end give an empty sprite."""
        return self.slots[index].load() if 0 <= index < len(self.slots) else empty_sprite()


@dataclass(frozen=True)
class BuiltView:
    view: ObjectView
    sprite: Sprite


type PreviewBuilder = Callable[[PreviewSource], tuple[BuiltView, ...]]


def built(role: ViewRole, sprite: Sprite) -> BuiltView:
    return BuiltView(view=ObjectView(role=role, number=1), sprite=sprite)


def visible(views: tuple[BuiltView, ...]) -> tuple[BuiltView, ...]:
    return tuple(view for view in views if not view.sprite.is_empty)
