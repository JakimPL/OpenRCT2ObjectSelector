import threading
from collections.abc import Callable

from objectselector.browse.snapshot import Snapshot


class StateCache:
    """Snapshots of resolved selections, each computed once and kept until a change drops it.

    Writes that change decisions or the view hold ``lock`` while they save and drop, so no request computes a
    snapshot between the two and caches an outdated result.
    """

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.snapshots: dict[int, Snapshot] = {}

    def get(self, selection: int, compute: Callable[[], Snapshot]) -> Snapshot:
        """The cached snapshot; requests arriving together wait and share one computation."""
        with self.lock:
            if selection not in self.snapshots:
                self.snapshots[selection] = compute()
            return self.snapshots[selection]

    def drop(self, selection: int) -> None:
        with self.lock:
            self.snapshots.pop(selection, None)

    def clear(self) -> None:
        with self.lock:
            self.snapshots.clear()
