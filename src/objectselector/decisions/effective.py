from collections.abc import Iterable
from typing import Final

from objectselector.decisions.model import Decision, Origin, Resolution, State

OWN_STATES: Final[dict[Decision, State]] = {
    Decision.KEEP: State.KEEP,
    Decision.REJECT: State.REJECT,
    Decision.UNDECIDED: State.UNDECIDED,
}
UNDECIDED: Final = Resolution(state=State.UNDECIDED, origin=Origin.NONE)


def resolve(own: Decision | None, parents: Iterable[Decision | None]) -> Resolution:
    """Combines an object's own choice with the choices for the themes it belongs to.

    The object's own choice always wins, an explicit "decide later" included. Without one, the most permissive theme decides: any kept theme keeps it,
    any undecided theme leaves it undecided, and it is rejected only when every one of its themes is rejected.
    """
    if own is not None:
        return Resolution(state=OWN_STATES[own], origin=Origin.OWN)
    choices = list(parents)
    if Decision.KEEP in choices:
        return Resolution(state=State.KEEP, origin=Origin.THEME)
    if choices and all(choice == Decision.REJECT for choice in choices):
        return Resolution(state=State.REJECT, origin=Origin.THEME)
    return UNDECIDED
