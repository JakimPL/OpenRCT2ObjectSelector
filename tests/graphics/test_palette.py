from dataclasses import dataclass

import pytest

from objectselector.graphics.palette import (
    CHANGEABLE_INDICES,
    NO_RAMP,
    PRIMARY_REMAP_RAMP,
    RAMP_TABLE,
    SHADE_TABLE,
    STANDARD_PALETTE,
    PaletteIndexKind,
    index_kind,
    ramp_of,
    shade_of,
)


@dataclass(frozen=True)
class IndexCase:
    index: int
    kind: PaletteIndexKind
    ramp: int
    shade: int


@pytest.mark.parametrize(
    "case",
    [
        IndexCase(index=0, kind=PaletteIndexKind.TRANSPARENT, ramp=NO_RAMP, shade=NO_RAMP),
        IndexCase(index=5, kind=PaletteIndexKind.SPECIAL, ramp=NO_RAMP, shade=NO_RAMP),
        IndexCase(index=10, kind=PaletteIndexKind.NORMAL, ramp=0, shade=0),
        IndexCase(index=33, kind=PaletteIndexKind.NORMAL, ramp=1, shade=11),
        IndexCase(index=50, kind=PaletteIndexKind.TERTIARY_REMAP, ramp=3, shade=4),
        IndexCase(index=205, kind=PaletteIndexKind.SECONDARY_REMAP, ramp=16, shade=3),
        IndexCase(index=227, kind=PaletteIndexKind.SPECIAL, ramp=NO_RAMP, shade=NO_RAMP),
        IndexCase(index=235, kind=PaletteIndexKind.ANIMATED, ramp=NO_RAMP, shade=NO_RAMP),
        IndexCase(index=250, kind=PaletteIndexKind.PRIMARY_REMAP, ramp=PRIMARY_REMAP_RAMP, shade=7),
        IndexCase(index=255, kind=PaletteIndexKind.SPECIAL, ramp=NO_RAMP, shade=NO_RAMP),
    ],
)
def test_classifies_palette_indices(case: IndexCase) -> None:
    assert index_kind(case.index) == case.kind
    assert ramp_of(case.index) == case.ramp == RAMP_TABLE[case.index]
    assert shade_of(case.index) == case.shade == SHADE_TABLE[case.index]


def test_palette_is_complete() -> None:
    assert STANDARD_PALETTE.shape == (256, 3)


def test_changeable_indices_exclude_special_and_primary_remap() -> None:
    kinds = {index_kind(int(index)) for index in CHANGEABLE_INDICES}
    assert kinds == {
        PaletteIndexKind.NORMAL,
        PaletteIndexKind.SECONDARY_REMAP,
        PaletteIndexKind.TERTIARY_REMAP,
    }
