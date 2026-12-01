from objectselector.browse.view import CatalogView, set_aside_exported
from objectselector.catalog.record import ExportedTheme, ObjectPart, PartKind
from tests.fixtures.views import VILLAGE_TOKEN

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


CASTLE = "json:a.scenery_group.castle"


def test_a_color_set_widens_on_request(view: CatalogView) -> None:
    assert view.color_set(BLUE) == [RED, BLUE]
    assert view.widened([BLUE, TOWER], all_colors=False) == [BLUE, TOWER]
    assert view.widened([BLUE, RED, TOWER], all_colors=True) == [RED, BLUE, TOWER]


def test_themes_of_yours_are_listed_by_name(village_view: CatalogView) -> None:
    assert [theme.name for theme in village_view.custom_themes] == ["Village"]
    assert village_view.custom_themes[0].reference.key == f"json:objectselector.scenery_group.{VILLAGE_TOKEN}"


def test_exported_groups_are_set_apart(view: CatalogView) -> None:
    castle = view.objects[CASTLE]
    castle.record = castle.record.model_copy(update={"exported_theme": ExportedTheme(token=VILLAGE_TOKEN, icon=None)})
    themes = dict(view.themes)
    exported = set_aside_exported(themes, view.objects)
    assert list(exported) == [CASTLE] and CASTLE not in themes
    assert view.objects[TOWER].themes == ["json:a.scenery_group.garden"]
    assert view.objects[RED].themes == []
