import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Final

from objectselector.library.model import Removal, RemovedFile
from objectselector.objects.types import ObjectType

SCHEMA: Final = """
CREATE TABLE IF NOT EXISTS removals (
    identifier INTEGER PRIMARY KEY,
    key TEXT NOT NULL,
    name TEXT NOT NULL,
    object_type TEXT NOT NULL,
    removed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS removed_files (
    removal INTEGER NOT NULL REFERENCES removals(identifier) ON DELETE CASCADE,
    path TEXT NOT NULL,
    quarantined TEXT NOT NULL,
    identity TEXT,
    PRIMARY KEY (removal, path)
);
"""
BUSY_TIMEOUT_SECONDS: Final = 10.0


class LibraryStore:
    """Remembers every object taken out of the library and where its files went.

    The record outlives indexing, so objects the game later puts back into the object folder can be recognized.
    The web server calls the store from several threads at once, so every method takes the store's lock.
    """

    def __init__(self, database: Path) -> None:
        database.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.connection = sqlite3.connect(database, timeout=BUSY_TIMEOUT_SECONDS, check_same_thread=False)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        self.connection.executescript(SCHEMA)

    def close(self) -> None:
        with self.lock:
            self.connection.close()

    def record(self, removals: list[Removal]) -> None:
        """Writes several removals in one transaction."""
        with self.lock, self.connection:
            for removal in removals:
                cursor = self.connection.execute(
                    "INSERT INTO removals (key, name, object_type, removed_at) VALUES (?, ?, ?, ?)",
                    (removal.key, removal.name, removal.object_type.value, removal.removed_at.isoformat()),
                )
                self.connection.executemany(
                    "INSERT INTO removed_files (removal, path, quarantined, identity) VALUES (?, ?, ?, ?)",
                    ((cursor.lastrowid, item.path, item.quarantined, item.identity) for item in removal.files),
                )

    def removals(self) -> list[Removal]:
        """Every removal so far, oldest first."""
        with self.lock:
            rows = self.connection.execute(
                "SELECT identifier, key, name, object_type, removed_at FROM removals ORDER BY identifier"
            ).fetchall()
            files = self.connection.execute(
                "SELECT removal, path, quarantined, identity FROM removed_files ORDER BY removal, rowid"
            ).fetchall()
        by_removal: dict[int, list[RemovedFile]] = {}
        for removal, path, quarantined, identity in files:
            by_removal.setdefault(removal, []).append(
                RemovedFile(path=path, quarantined=quarantined, identity=identity)
            )
        return [
            Removal(
                key=key,
                name=name,
                object_type=ObjectType(object_type),
                removed_at=datetime.fromisoformat(removed_at),
                files=tuple(by_removal.get(identifier, [])),
            )
            for identifier, key, name, object_type, removed_at in rows
        ]
