import sqlite3
from typing import Final

from objectselector.similarity.grouping import ObjectGroups
from objectselector.similarity.neighbors import Neighbor

SCHEMA: Final = """
CREATE TABLE IF NOT EXISTS groups (
    path TEXT PRIMARY KEY,
    duplicate TEXT NOT NULL,
    variant TEXT NOT NULL,
    family TEXT
);
CREATE INDEX IF NOT EXISTS groups_variant ON groups (variant);
CREATE INDEX IF NOT EXISTS groups_family ON groups (family);
CREATE TABLE IF NOT EXISTS neighbors (
    path TEXT NOT NULL,
    neighbor TEXT NOT NULL,
    distance INTEGER NOT NULL,
    PRIMARY KEY (path, neighbor)
);
CREATE TABLE IF NOT EXISTS grouping_source (
    single INTEGER PRIMARY KEY CHECK (single = 1),
    source TEXT NOT NULL
);
"""


class SimilarityStore:
    """Group assignments and look-alike lists, kept in the catalog database next to the records they describe."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.connection.executescript(SCHEMA)

    def replace(self, groups: dict[str, ObjectGroups], neighbors: dict[str, list[Neighbor]]) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM groups")
            self.connection.execute("DELETE FROM neighbors")
            self.connection.executemany(
                "INSERT INTO groups (path, duplicate, variant, family) VALUES (?, ?, ?, ?)",
                ((path, item.duplicate, item.variant, item.family) for path, item in groups.items()),
            )
            self.connection.executemany(
                "INSERT INTO neighbors (path, neighbor, distance) VALUES (?, ?, ?)",
                ((path, item.path, item.distance) for path, items in neighbors.items() for item in items),
            )

    def grouped_source(self) -> str | None:
        """The catalog state the stored groups were built from, or ``None`` before the first grouping."""
        row = self.connection.execute("SELECT source FROM grouping_source").fetchone()
        return str(row[0]) if row is not None else None

    def set_grouped_source(self, source: str) -> None:
        with self.connection:
            self.connection.execute("INSERT OR REPLACE INTO grouping_source (single, source) VALUES (1, ?)", (source,))

    def groups(self) -> dict[str, ObjectGroups]:
        rows = self.connection.execute("SELECT path, duplicate, variant, family FROM groups")
        return {
            path: ObjectGroups(duplicate=duplicate, variant=variant, family=family)
            for path, duplicate, variant, family in rows
        }

    def all_neighbors(self) -> dict[str, list[Neighbor]]:
        found: dict[str, list[Neighbor]] = {}
        rows = self.connection.execute(
            "SELECT path, neighbor, distance FROM neighbors ORDER BY path, distance, neighbor"
        )
        for path, neighbor, distance in rows:
            found.setdefault(path, []).append(Neighbor(path=neighbor, distance=distance))
        return found

    def neighbors(self, path: str) -> list[Neighbor]:
        rows = self.connection.execute(
            "SELECT neighbor, distance FROM neighbors WHERE path = ? ORDER BY distance, neighbor", (path,)
        )
        return [Neighbor(path=neighbor, distance=distance) for neighbor, distance in rows]
