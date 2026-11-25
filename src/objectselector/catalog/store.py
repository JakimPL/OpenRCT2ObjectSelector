import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Final

from objectselector.catalog.record import FileStamp, ObjectRecord

SCHEMA: Final = """
CREATE TABLE IF NOT EXISTS objects (
    path TEXT PRIMARY KEY,
    size INTEGER NOT NULL,
    modified REAL NOT NULL,
    record TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS views (
    path TEXT PRIMARY KEY REFERENCES objects(path) ON DELETE CASCADE,
    data BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS thumbnails (
    path TEXT PRIMARY KEY REFERENCES objects(path) ON DELETE CASCADE,
    png BLOB NOT NULL
);
"""


class CatalogStore:
    """The SQLite file that keeps object records, their preview sprites and thumbnails between runs."""

    def __init__(self, database: Path) -> None:
        database.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(database, check_same_thread=False)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        self.connection.executescript(SCHEMA)

    def close(self) -> None:
        self.connection.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self.connection:
            yield

    def stamps(self) -> dict[str, FileStamp]:
        rows = self.connection.execute("SELECT path, size, modified FROM objects")
        return {path: FileStamp(path=path, size=size, modified=modified) for path, size, modified in rows}

    def save(self, record: ObjectRecord, views: bytes | None, thumbnail: bytes | None) -> None:
        self.connection.execute(
            "INSERT OR REPLACE INTO objects (path, size, modified, record) VALUES (?, ?, ?, ?)",
            (record.path, record.stamp.size, record.stamp.modified, record.model_dump_json()),
        )
        self.replace_blob("views", "data", record.path, views)
        self.replace_blob("thumbnails", "png", record.path, thumbnail)

    def replace_blob(self, table: str, column: str, path: str, data: bytes | None) -> None:
        self.connection.execute(f"DELETE FROM {table} WHERE path = ?", (path,))
        if data is not None:
            self.connection.execute(f"INSERT INTO {table} (path, {column}) VALUES (?, ?)", (path, data))

    def remove(self, paths: Iterable[str]) -> None:
        self.connection.executemany("DELETE FROM objects WHERE path = ?", ((path,) for path in paths))

    def records(self) -> list[ObjectRecord]:
        rows = self.connection.execute("SELECT record FROM objects ORDER BY path")
        return [ObjectRecord.model_validate_json(record) for (record,) in rows]

    def record(self, path: str) -> ObjectRecord | None:
        row = self.connection.execute("SELECT record FROM objects WHERE path = ?", (path,)).fetchone()
        return ObjectRecord.model_validate_json(row[0]) if row is not None else None

    def views(self, path: str) -> bytes | None:
        row = self.connection.execute("SELECT data FROM views WHERE path = ?", (path,)).fetchone()
        return bytes(row[0]) if row is not None else None

    def thumbnail(self, path: str) -> bytes | None:
        row = self.connection.execute("SELECT png FROM thumbnails WHERE path = ?", (path,)).fetchone()
        return bytes(row[0]) if row is not None else None

    def count(self) -> int:
        row = self.connection.execute("SELECT COUNT(*) FROM objects").fetchone()
        return int(row[0])
