from objectselector.browse.view import CatalogView, CustomThemeEntry, ThemeEntry, ThemeSource
from objectselector.custom_themes.keys import custom_key
from objectselector.custom_themes.linking import with_custom_themes
from objectselector.custom_themes.model import CustomTheme
from objectselector.objects.types import ObjectType
from tests.fixtures.views import SHARED_TOKEN, VILLAGE_TOKEN

CASTLE = "json:a.scenery_group.castle"
GARDEN = "json:a.scenery_group.garden"
RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"
VILLAGE = custom_key(VILLAGE_TOKEN)


class TestLinkingScenario:
    """Puts themes of yours into a view, changes them and takes them out again."""

    def test_members_the_catalog_holds_are_linked_by_name(self, village_view: CatalogView) -> None:
        theme = village_view.theme(VILLAGE)
        assert isinstance(theme, CustomThemeEntry)
        assert theme.members == [TOWER, RED]
        assert theme.source == ThemeSource.YOURS
        assert village_view.objects[TOWER].themes == [CASTLE, GARDEN, VILLAGE]
        assert village_view.objects[RED].themes == [CASTLE, VILLAGE]
        assert village_view.objects[BLUE].themes == [CASTLE]

    def test_the_icon_falls_back_to_the_first_member_present(self, village_view: CatalogView) -> None:
        theme = village_view.theme(VILLAGE)
        assert isinstance(theme, CustomThemeEntry)
        assert (theme.icon, theme.icon_path) == (TOWER, "tower.parkobj")

    def test_a_chosen_icon_is_kept(self, view: CatalogView, village: CustomTheme) -> None:
        theme = with_custom_themes(view, [village.model_copy(update={"icon": RED})]).theme(VILLAGE)
        assert isinstance(theme, CustomThemeEntry)
        assert theme.icon == RED

    def test_linking_again_replaces_the_old_links(self, village_view: CatalogView, village: CustomTheme) -> None:
        smaller = with_custom_themes(village_view, [village.model_copy(update={"members": (RED,)})])
        assert smaller.themes[VILLAGE].members == [RED]
        assert smaller.objects[TOWER].themes == [CASTLE, GARDEN]
        emptied = with_custom_themes(smaller, [])
        assert VILLAGE not in emptied.themes
        assert emptied.objects[RED].themes == [CASTLE]

    def test_the_old_view_stays_as_it_was(self, view: CatalogView, village: CustomTheme) -> None:
        with_custom_themes(view, [village])
        assert VILLAGE not in view.themes
        assert view.objects[TOWER].themes == [CASTLE, GARDEN]

    def test_unchanged_objects_are_shared(self, view: CatalogView, village_view: CatalogView) -> None:
        assert village_view.objects[BLUE] is view.objects[BLUE]
        assert village_view.objects[TOWER] is not view.objects[TOWER]

    def test_the_exported_group_resolves_to_the_theme(self, village_view: CatalogView) -> None:
        theme = village_view.theme(VILLAGE)
        assert village_view.resolve(theme.reference, ObjectType.SCENERY_GROUP) == VILLAGE


SHARED_GROUP = f"json:objectselector.scenery_group.{SHARED_TOKEN}"
SHARED = custom_key(SHARED_TOKEN)


class TestExportedGroupScenario:
    """A group exported by the selector is a theme of its own until its theme is stored, then stands in for it."""

    def test_an_unmatched_group_is_listed_like_any_group(self, shared_view: CatalogView) -> None:
        group = shared_view.theme(SHARED_GROUP)
        assert isinstance(group, ThemeEntry) and group.exported_theme is not None
        assert shared_view.objects[TOWER].themes == [CASTLE, GARDEN, SHARED_GROUP]

    def test_a_stored_theme_takes_the_group_s_place(self, shared_view: CatalogView) -> None:
        stored = CustomTheme(token=SHARED_TOKEN, name="Shared village", icon=None, members=(TOWER,))
        linked = with_custom_themes(shared_view, [stored])
        assert SHARED_GROUP not in linked.themes
        assert linked.objects[TOWER].themes == [CASTLE, GARDEN, SHARED]
        assert linked.objects[RED].themes == [CASTLE]
        group = shared_view.exported.themes[SHARED_GROUP]
        assert linked.resolve(group.reference, ObjectType.SCENERY_GROUP) == SHARED

    def test_the_group_comes_back_when_its_theme_goes(self, shared_view: CatalogView) -> None:
        stored = CustomTheme(token=SHARED_TOKEN, name="Shared village", icon=None, members=(TOWER,))
        again = with_custom_themes(with_custom_themes(shared_view, [stored]), [])
        assert SHARED_GROUP in again.themes
        assert again.objects[RED].themes == [CASTLE, SHARED_GROUP]
