import threading
from collections.abc import Callable

from objectselector.browse.states import SelectionState


class StateCache:
    """Resolved selection states, each computed once and kept until a change drops it.

    Writes that change decisions hold ``lock`` while they save and drop, so no request computes a state between the
    two and caches an outdated result.
    """

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.states: dict[int, SelectionState] = {}

    def get(self, selection: int, compute: Callable[[], SelectionState]) -> SelectionState:
        """The cached state; requests arriving together wait and share one computation."""
        with self.lock:
            if selection not in self.states:
                self.states[selection] = compute()
            return self.states[selection]

    def drop(self, selection: int) -> None:
        with self.lock:
            self.states.pop(selection, None)

    def clear(self) -> None:
        with self.lock:
            self.states.clear()
