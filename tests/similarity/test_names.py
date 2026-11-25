from dataclasses import dataclass

import pytest

from objectselector.similarity.names import json_stem, legacy_stem


@dataclass(frozen=True)
class StemCase:
    name: str
    expected: str | None


@pytest.mark.parametrize(
    "case",
    [
        StemCase(name="DEPCST10", expected="DEPCST"),
        StemCase(name="1J-ASQ2 ", expected="1J-ASQ"),
        StemCase(name="MG-RCK16", expected="MG-RCK"),
        StemCase(name="BUSH", expected=None),
        StemCase(name="AB1", expected=None),
    ],
)
def test_legacy_stem(case: StemCase) -> None:
    assert legacy_stem(case.name) == case.expected


@pytest.mark.parametrize(
    "case",
    [
        StemCase(name="acefanatic02.scenery_small.table_a_hda", expected="acefanatic02:table"),
        StemCase(name="MK98.scenery_small.Fisch_Window_38", expected="mk98:fisch_window"),
        StemCase(name="rct2.ride.ab", expected=None),
        StemCase(name="nodots", expected=None),
    ],
)
def test_json_stem(case: StemCase) -> None:
    assert json_stem(case.name) == case.expected
