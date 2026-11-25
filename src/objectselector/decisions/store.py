import sqlite3
from pathlib import Path
from typing import Final

from objectselector.decisions.model import THEME_DECISIONS, Decision, Selection
from objectselector.errors import InvalidThemeDecisionError, SelectionExistsError, UnknownSelectionError

SCHEMA: Final = """
CREATE TABLE IF NOT EXISTS selections (
    identifier INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS object_decisions (
    selection INTEGER NOT NULL REFERENCES selections(identifier) ON DELETE CASCADE,
    key TEXT NOT NULL,
    decision TEXT NOT NULL,
    PRIMARY KEY (selection, key)
);
CREATE TABLE IF NOT EXISTS theme_decisions (
    selection INTEGER NOT NULL REFERENCES selections(identifier) ON DELETE CASCADE,
    key TEXT NOT NULL,
    decision TEXT NOT NULL,
    PRIMARY KEY (selection, key)
);
"""
OBJECT_TABLE: Final = "object_decisions"
THEME_TABLE: Final = "theme_decisions"


class DecisionStore:
    """The user's choices, kept apart from the rebuildable catalog.

    Decisions are stored by object identity (the key a park file uses), so they survive re-indexing and moving files.
    Object and theme choices live in separate tables: changing a theme never rewrites an object's own choice.
    """

    def __init__(self, database: Path) -> None:
        database.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(database, check_same_thread=False)
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript(SCHEMA)

    def close(self) -> None:
        self.connection.close()

    def selections(self) -> list[Selection]:
        rows = self.connection.execute("SELECT identifier, name FROM selections ORDER BY name")
        return [Selection(identifier=identifier, name=name) for identifier, name in rows]

    def selection(self, identifier: int) -> Selection:
        row = self.connection.execute(
            "SELECT identifier, name FROM selections WHERE identifier = ?", (identifier,)
        ).fetchone()
        if row is None:
            raise UnknownSelectionError(identifier)
        return Selection(identifier=row[0], name=row[1])

    def create(self, name: str) -> Selection:
        try:
            with self.connection:
                cursor = self.connection.execute("INSERT INTO selections (name) VALUES (?)", (name,))
        except sqlite3.IntegrityError as error:
            raise SelectionExistsError(name) from error
        identifier = cursor.lastrowid
        if identifier is None:
            raise UnknownSelectionError(0)
        return Selection(identifier=identifier, name=name)

    def rename(self, identifier: int, name: str) -> Selection:
        self.selection(identifier)
        try:
            with self.connection:
                self.connection.execute("UPDATE selections SET name = ? WHERE identifier = ?", (name, identifier))
        except sqlite3.IntegrityError as error:
            raise SelectionExistsError(name) from error
        return Selection(identifier=identifier, name=name)

    def delete(self, identifier: int) -> None:
        self.selection(identifier)
        with self.connection:
            self.connection.execute("DELETE FROM selections WHERE identifier = ?", (identifier,))

    def decisions(self, table: str, selection: int) -> dict[str, Decision]:
        rows = self.connection.execute(f"SELECT key, decision FROM {table} WHERE selection = ?", (selection,))
        return {key: Decision(decision) for key, decision in rows}

    def object_decisions(self, selection: int) -> dict[str, Decision]:
        return self.decisions(OBJECT_TABLE, selection)

    def theme_decisions(self, selection: int) -> dict[str, Decision]:
        return self.decisions(THEME_TABLE, selection)

    def apply(self, table: str, selection: int, changes: dict[str, Decision | None]) -> dict[str, Decision | None]:
        """Sets or clears (``None``) decisions in one transaction and returns what they were before, for undo."""
        self.selection(selection)
        current = self.decisions(table, selection)
        previous = {key: current.get(key) for key in changes}
        with self.connection:
            for key, decision in changes.items():
                if decision is None:
                    self.connection.execute(f"DELETE FROM {table} WHERE selection = ? AND key = ?", (selection, key))
                else:
                    self.connection.execute(
                        f"INSERT OR REPLACE INTO {table} (selection, key, decision) VALUES (?, ?, ?)",
                        (selection, key, decision.value),
                    )
        return previous

    def set_objects(self, selection: int, changes: dict[str, Decision | None]) -> dict[str, Decision | None]:
        return self.apply(OBJECT_TABLE, selection, changes)

    def set_theme(self, selection: int, key: str, decision: Decision | None) -> Decision | None:
        if decision is not None and decision not in THEME_DECISIONS:
            raise InvalidThemeDecisionError(decision)
        return self.apply(THEME_TABLE, selection, {key: decision})[key]
