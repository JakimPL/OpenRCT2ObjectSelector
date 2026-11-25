from dataclasses import dataclass

import pytest

from objectselector.decisions.effective import resolve
from objectselector.decisions.model import Decision, Origin, State


@dataclass(frozen=True)
class ResolveCase:
    own: Decision | None
    parents: tuple[Decision | None, ...]
    state: State
    origin: Origin


@pytest.mark.parametrize(
    "case",
    [
        ResolveCase(own=None, parents=(), state=State.UNDECIDED, origin=Origin.NONE),
        ResolveCase(own=Decision.REJECT, parents=(Decision.KEEP,), state=State.REJECT, origin=Origin.OWN),
        ResolveCase(own=Decision.KEEP, parents=(Decision.REJECT,), state=State.KEEP, origin=Origin.OWN),
        ResolveCase(own=None, parents=(Decision.REJECT, Decision.KEEP), state=State.KEEP, origin=Origin.THEME),
        ResolveCase(own=None, parents=(Decision.REJECT, None), state=State.UNDECIDED, origin=Origin.NONE),
        ResolveCase(own=None, parents=(Decision.REJECT, Decision.REJECT), state=State.REJECT, origin=Origin.THEME),
        ResolveCase(own=Decision.UNDECIDED, parents=(Decision.KEEP,), state=State.UNDECIDED, origin=Origin.OWN),
    ],
)
def test_most_permissive_parent_wins_unless_the_object_decides(case: ResolveCase) -> None:
    resolution = resolve(case.own, case.parents)
    assert (resolution.state, resolution.origin) == (case.state, case.origin)
    assert resolution.decided == (case.state != State.UNDECIDED)
