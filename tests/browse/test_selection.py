from objectselector.browse.selection import kept_in_other_themes, selected_references
from objectselector.browse.states import compute_state
from objectselector.browse.view import CatalogView
from objectselector.custom_themes.keys import custom_key, group_reference
from objectselector.decisions.model import Decision
from tests.fixtures.views import VILLAGE_TOKEN

CASTLE = "json:a.scenery_group.castle"
GARDEN = "json:a.scenery_group.garden"
RED = "json:a.scenery_wall.red"
TOWER = "json:a.scenery_small.tower"


def test_only_other_kept_themes_count(view: CatalogView) -> None:
    both_kept = compute_state(view, {}, {CASTLE: Decision.KEEP, GARDEN: Decision.KEEP})
    assert kept_in_other_themes(view.objects[TOWER], both_kept, CASTLE) == 1
    assert kept_in_other_themes(view.objects[RED], both_kept, CASTLE) == 0
    garden_rejected = compute_state(view, {}, {CASTLE: Decision.KEEP, GARDEN: Decision.REJECT})
    assert kept_in_other_themes(view.objects[TOWER], garden_rejected, CASTLE) == 0
    only_garden = compute_state(view, {}, {GARDEN: Decision.KEEP})
    assert kept_in_other_themes(view.objects[TOWER], only_garden, CASTLE) == 1
    assert kept_in_other_themes(view.objects[TOWER], only_garden, GARDEN) == 0


def test_a_kept_theme_of_yours_brings_its_exported_group(village_view: CatalogView) -> None:
    state = compute_state(village_view, {}, {custom_key(VILLAGE_TOKEN): Decision.KEEP})
    references = selected_references(village_view, state)
    assert group_reference(VILLAGE_TOKEN) in references
    assert village_view.objects[TOWER].reference in references
    assert village_view.objects[RED].reference in references
