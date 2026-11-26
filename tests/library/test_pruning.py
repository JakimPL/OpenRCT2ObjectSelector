from objectselector.browse.view import CatalogView
from objectselector.library.pruning import pruned

CASTLE = "json:a.scenery_group.castle"
GARDEN = "json:a.scenery_group.garden"
RED = "json:a.scenery_wall.red"
BLUE = "json:a.scenery_wall.blue"
TOWER = "json:a.scenery_small.tower"


class TestPruningScenario:
    """Taking objects out of a view keeps its themes, color sets and neighbors joined up."""

    def test_a_removed_set_head_hands_the_set_to_the_next_color(self, view: CatalogView) -> None:
        result = pruned(view, {RED})
        assert RED not in result.objects
        assert result.sets[BLUE] == [BLUE] and RED not in result.sets
        assert result.objects[BLUE].set_key == BLUE
        assert result.neighbors_of == {BLUE: [TOWER]}
        assert result.themes[CASTLE].members == [BLUE, TOWER]

    def test_a_removed_theme_leaves_its_members(self, view: CatalogView) -> None:
        result = pruned(view, {CASTLE})
        assert CASTLE not in result.themes and CASTLE not in result.objects
        assert result.objects[TOWER].themes == [GARDEN]
        assert result.objects[RED].themes == []
        assert result.themes[GARDEN].members == [TOWER]

    def test_a_removed_member_leaves_every_theme_and_neighbor_list(self, view: CatalogView) -> None:
        result = pruned(view, {TOWER})
        assert result.themes[CASTLE].members == [RED, BLUE]
        assert result.themes[GARDEN].members == []
        assert result.neighbors_of == {RED: []}
        assert TOWER not in result.sets

    def test_the_old_view_stays_as_it_was(self, view: CatalogView) -> None:
        before = view.objects[TOWER].themes.copy()
        pruned(view, {CASTLE, RED})
        assert view.objects[TOWER].themes == before
        assert view.objects[BLUE].set_key == RED
        assert RED in view.objects and CASTLE in view.themes

    def test_a_whole_set_can_go(self, view: CatalogView) -> None:
        result = pruned(view, {RED, BLUE})
        assert RED not in result.sets and BLUE not in result.sets
        assert result.neighbors_of == {}
