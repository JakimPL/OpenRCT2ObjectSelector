from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict


class Decision(StrEnum):
    """A choice the user made for one object or one theme.

    ``UNDECIDED`` is an object's explicit "decide later": it overrides its themes the way keep and reject do.
    Themes take only keep and reject.
    """

    KEEP = "keep"
    REJECT = "reject"
    UNDECIDED = "undecided"


THEME_DECISIONS: Final = frozenset({Decision.KEEP, Decision.REJECT})


class State(StrEnum):
    """Where an object or theme ends up once inherited choices are taken into account."""

    KEEP = "keep"
    REJECT = "reject"
    UNDECIDED = "undecided"


class Origin(StrEnum):
    """What produced an object's state: its own choice, its themes, or nothing yet."""

    OWN = "own"
    THEME = "theme"
    NONE = "none"


class Resolution(BaseModel):
    model_config = ConfigDict(frozen=True)

    state: State
    origin: Origin

    @property
    def decided(self) -> bool:
        return self.state != State.UNDECIDED


class Selection(BaseModel):
    """A named set of decisions, so one catalog can serve several parks."""

    model_config = ConfigDict(frozen=True)

    identifier: int
    name: str


class Reversal(BaseModel):
    """Puts back an earlier decision while the current one is still the decision that replaced it."""

    model_config = ConfigDict(frozen=True)

    restore: Decision | None
    expected: Decision | None


class RestoreOutcome(BaseModel):
    """Which decisions an undo put back, and which it left because someone changed them again."""

    model_config = ConfigDict(frozen=True)

    restored: tuple[str, ...]
    skipped: tuple[str, ...]
