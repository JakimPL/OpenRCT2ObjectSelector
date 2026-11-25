from dataclasses import dataclass

import pytest

from objectselector.errors import ImageReferenceError
from objectselector.formats.parkobj.references import ImageReference, ReferenceKind, parse_reference


@dataclass(frozen=True)
class ReferenceCase:
    text: str
    expected: ImageReference


@pytest.mark.parametrize(
    "case",
    [
        ReferenceCase(text="", expected=ImageReference(kind=ReferenceKind.EMPTY, source="", indices=())),
        ReferenceCase(text="$G1[5]", expected=ImageReference(kind=ReferenceKind.G1, source="", indices=(5,))),
        ReferenceCase(text="$CSG[3..1]", expected=ImageReference(kind=ReferenceKind.CSG, source="", indices=())),
        ReferenceCase(
            text="$RCT2:OBJDATA/TBR.DAT[0..2]",
            expected=ImageReference(kind=ReferenceKind.LEGACY_OBJECT, source="TBR.DAT", indices=(0, 1, 2)),
        ),
        ReferenceCase(
            text="$LGX:images.dat",
            expected=ImageReference(kind=ReferenceKind.ARCHIVE, source="images.dat", indices=None),
        ),
        ReferenceCase(
            text="images/0.png", expected=ImageReference(kind=ReferenceKind.FILE, source="images/0.png", indices=None)
        ),
    ],
)
def test_parse_reference(case: ReferenceCase) -> None:
    assert parse_reference(case.text) == case.expected


@pytest.mark.parametrize("text", ["$G1", "$RCT2:OBJDATA/TBR.DAT", "$LGX:images.dat[a..b]"])
def test_malformed_references_raise(text: str) -> None:
    with pytest.raises(ImageReferenceError):
        parse_reference(text)
