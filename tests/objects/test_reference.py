from dataclasses import dataclass

import pytest

from objectselector.objects.reference import normalize_version


@dataclass(frozen=True)
class VersionCase:
    raw: str | None
    expected: str


@pytest.mark.parametrize(
    "case",
    [
        VersionCase(raw=None, expected="0.0.0"),
        VersionCase(raw="", expected="0.0.0"),
        VersionCase(raw="1.0", expected="1.0.0"),
        VersionCase(raw="2.03.4.5", expected="2.3.4"),
        VersionCase(raw="1.beta", expected="1.0.0"),
    ],
)
def test_normalize_version(case: VersionCase) -> None:
    assert normalize_version(case.raw) == case.expected
