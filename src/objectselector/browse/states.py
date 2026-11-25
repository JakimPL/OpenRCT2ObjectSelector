from collections import Counter
from dataclasses import dataclass

from objectselector.browse.view import CatalogView
from objectselector.decisions.effective import resolve
from objectselector.decisions.model import Decision, Resolution, State


@dataclass(frozen=True)
class SetSummary:
    """How the colors of one set stand: kept if any is kept, rejected if all are, and whether they differ."""

    state: State
    mixed: bool


@dataclass(frozen=True)
class ThemeSummary:
    decision: Decision | None
    kept_members: int
    own_choices: int

    @property
    def partly_kept(self) -> bool:
        return self.kept_members > 0 and self.decision != Decision.KEEP


@dataclass(frozen=True)
class SelectionState:
    """The resolved state of every object for one selection, recomputed whenever a decision changes."""

    objects: dict[str, Resolution]
    own: dict[str, Decision]
    themes: dict[str, Decision]

    def summarize_set(self, members: list[str]) -> SetSummary:
        states = [self.objects[key].state for key in members]
        if State.KEEP in states:
            state = State.KEEP
        elif all(item == State.REJECT for item in states):
            state = State.REJECT
        else:
            state = State.UNDECIDED
        return SetSummary(state=state, mixed=len(set(states)) > 1)

    def summarize_theme(self, key: str, members: list[str]) -> ThemeSummary:
        return ThemeSummary(
            decision=self.themes.get(key),
            kept_members=sum(1 for member in members if self.objects[member].state == State.KEEP),
            own_choices=sum(1 for member in members if member in self.own),
        )

    def counts(self) -> Counter[State]:
        return Counter(resolution.state for resolution in self.objects.values())


def compute_state(view: CatalogView, own: dict[str, Decision], themes: dict[str, Decision]) -> SelectionState:
    objects = {
        key: resolve(own.get(key), [themes.get(theme) for theme in entry.themes]) for key, entry in view.objects.items()
    }
    return SelectionState(objects=objects, own=own, themes=themes)
