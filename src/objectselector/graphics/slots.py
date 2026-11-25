from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from objectselector.graphics.gx import GxArchive
from objectselector.graphics.sprite import Sprite, empty_sprite


class ImageSlot(Protocol):
    """One entry of an object's image table; decoding happens when the sprite is requested."""

    def load(self) -> Sprite: ...


@dataclass(frozen=True)
class ArchiveSlot:
    archive: GxArchive
    index: int
    x_override: int | None
    y_override: int | None

    def load(self) -> Sprite:
        if not 0 <= self.index < len(self.archive):
            return empty_sprite()
        sprite = self.archive.sprite(self.index)
        return Sprite(
            pixels=sprite.pixels,
            x_offset=sprite.x_offset if self.x_override is None else self.x_override,
            y_offset=sprite.y_offset if self.y_override is None else self.y_override,
        )


@dataclass(frozen=True)
class EmptySlot:
    def load(self) -> Sprite:
        return empty_sprite()


@dataclass(frozen=True)
class DeferredSlot:
    """A slot whose sprite comes from a loader, used for PNG images inside object files."""

    loader: Callable[[], Sprite]

    def load(self) -> Sprite:
        return self.loader()


def archive_slots(archive: GxArchive) -> tuple[ImageSlot, ...]:
    return tuple(
        ArchiveSlot(archive=archive, index=index, x_override=None, y_override=None) for index in range(len(archive))
    )
