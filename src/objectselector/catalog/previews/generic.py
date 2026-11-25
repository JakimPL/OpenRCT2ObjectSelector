from objectselector.catalog.previews.source import BuiltView, PreviewBuilder, PreviewSource
from objectselector.catalog.record import ObjectView, ViewRole


def indexed_views(role: ViewRole, indices: tuple[int, ...]) -> PreviewBuilder:
    """Makes a builder that shows fixed images of the table as they are, such as the rotations of scenery."""

    def build(source: PreviewSource) -> tuple[BuiltView, ...]:
        return tuple(
            BuiltView(view=ObjectView(role=role, number=number), sprite=source.sprite(index))
            for number, index in enumerate(indices, start=1)
            if index < len(source.slots)
        )

    return build
