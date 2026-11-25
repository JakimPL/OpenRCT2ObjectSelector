from objectselector.browse.view import CatalogView
from objectselector.catalog.record import ObjectPart, PartKind

RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"


def give_parts(view: CatalogView, key: str, *parts: ObjectPart) -> None:
    entry = view.objects[key]
    entry.record = entry.record.model_copy(update={"parts": parts})


def test_same_look_lists_other_objects_sharing_each_piece(view: CatalogView) -> None:
    path = ObjectPart(kind=PartKind.PATH, digest="p")
    railings = ObjectPart(kind=PartKind.RAILINGS, digest="r")
    give_parts(view, RED, path, railings)
    give_parts(view, BLUE, path)
    give_parts(view, TOWER, ObjectPart(kind=PartKind.RAILINGS, digest="other"))
    assert view.same_look(RED) == {PartKind.PATH: [BLUE]}
    assert view.same_look(BLUE) == {PartKind.PATH: [RED]}
    assert not view.same_look(TOWER)
