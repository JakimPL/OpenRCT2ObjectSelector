from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class Decision(StrEnum):
    """A choice the user made for one object or one theme."""

    KEEP = "keep"
    REJECT = "reject"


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
