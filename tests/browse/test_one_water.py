from objectselector.browse.one_water import with_one_water
from objectselector.browse.view import CatalogView
from objectselector.decisions.model import Decision
from tests.fixtures.palettes import BLUE_WATER, GREEN_WATER, SHARED_PALETTE

TOWER = "json:a.scenery_small.tower"


def test_keeping_a_water_object_sets_the_kept_one_undecided(water_view: CatalogView) -> None:
    current = {BLUE_WATER: Decision.KEEP, TOWER: Decision.KEEP, SHARED_PALETTE: Decision.REJECT}
    changes = with_one_water(water_view, current, {GREEN_WATER: Decision.KEEP})
    assert changes == {GREEN_WATER: Decision.KEEP, BLUE_WATER: None}


def test_other_changes_are_left_as_they_are(water_view: CatalogView) -> None:
    current = {BLUE_WATER: Decision.KEEP, "json:gone.water.old": Decision.KEEP}
    for changes in (
        {TOWER: Decision.KEEP},
        {GREEN_WATER: Decision.REJECT},
        {GREEN_WATER: Decision.KEEP, SHARED_PALETTE: Decision.KEEP},
    ):
        assert with_one_water(water_view, current, dict(changes)) == changes
    assert with_one_water(water_view, current, {GREEN_WATER: Decision.KEEP}) == {
        GREEN_WATER: Decision.KEEP,
        BLUE_WATER: None,
    }
