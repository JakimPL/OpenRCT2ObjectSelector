import sqlite3
import threading
from collections.abc import Callable
from functools import wraps
from pathlib import Path
from typing import Concatenate, Final

from objectselector.database import open_database
from objectselector.decisions.model import THEME_DECISIONS, Decision, RestoreOutcome, Reversal, Selection
from objectselector.errors import InvalidThemeDecisionError, SelectionExistsError, UnknownSelectionError
from objectselector.export.settings import ExportSettings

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
CREATE TABLE IF NOT EXISTS export_settings (
    selection INTEGER PRIMARY KEY REFERENCES selections(identifier) ON DELETE CASCADE,
    settings TEXT NOT NULL
);
"""
OBJECT_TABLE: Final = "object_decisions"
THEME_TABLE: Final = "theme_decisions"


def one_at_a_time[**Parameters, Result](
    method: Callable[Concatenate["DecisionStore", Parameters], Result],
) -> Callable[Concatenate["DecisionStore", Parameters], Result]:
    """Makes a store method wait for other threads' calls to finish, since they share one database connection."""

    @wraps(method)
    def waiting(store: "DecisionStore", /, *arguments: Parameters.args, **named: Parameters.kwargs) -> Result:
        with store.lock:
            return method(store, *arguments, **named)

    return waiting


class DecisionStore:
    """The user's choices, kept apart from the rebuildable catalog.

    Decisions are stored by object identity (the key a park file uses), so they survive re-indexing and moving files.
    Object and theme choices live in separate tables: changing a theme never rewrites an object's own choice.
    Each selection also keeps how it was last set up for export.
    The web server calls the store from several threads at once, so every method takes the store's lock.
    Other programs reading the file at the same time, such as a command-line export, read alongside the server.
    """

    def __init__(self, database: Path) -> None:
        self.lock = threading.RLock()
        self.connection = open_database(database, SCHEMA)

    @one_at_a_time
    def close(self) -> None:
        self.connection.close()

    @one_at_a_time
    def selections(self) -> list[Selection]:
        rows = self.connection.execute("SELECT identifier, name FROM selections ORDER BY name")
        return [Selection(identifier=identifier, name=name) for identifier, name in rows]

    @one_at_a_time
    def selection(self, identifier: int) -> Selection:
        row = self.connection.execute(
            "SELECT identifier, name FROM selections WHERE identifier = ?", (identifier,)
        ).fetchone()
        if row is None:
            raise UnknownSelectionError(identifier)
        return Selection(identifier=row[0], name=row[1])

    @one_at_a_time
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

    @one_at_a_time
    def rename(self, identifier: int, name: str) -> Selection:
        self.selection(identifier)
        try:
            with self.connection:
                self.connection.execute("UPDATE selections SET name = ? WHERE identifier = ?", (name, identifier))
        except sqlite3.IntegrityError as error:
            raise SelectionExistsError(name) from error
        return Selection(identifier=identifier, name=name)

    @one_at_a_time
    def delete(self, identifier: int) -> None:
        self.selection(identifier)
        with self.connection:
            self.connection.execute("DELETE FROM selections WHERE identifier = ?", (identifier,))

    @one_at_a_time
    def _decisions(self, table: str, selection: int) -> dict[str, Decision]:
        rows = self.connection.execute(f"SELECT key, decision FROM {table} WHERE selection = ?", (selection,))
        return {key: Decision(decision) for key, decision in rows}

    @one_at_a_time
    def object_decisions(self, selection: int) -> dict[str, Decision]:
        return self._decisions(OBJECT_TABLE, selection)

    @one_at_a_time
    def theme_decisions(self, selection: int) -> dict[str, Decision]:
        return self._decisions(THEME_TABLE, selection)

    @one_at_a_time
    def _apply(self, table: str, selection: int, changes: dict[str, Decision | None]) -> dict[str, Decision | None]:
        """Sets or clears (``None``) decisions in one transaction and returns what they were before, for undo."""
        self.selection(selection)
        current = self._decisions(table, selection)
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

    @one_at_a_time
    def replace(self, selection: int, themes: dict[str, Decision], objects: dict[str, Decision]) -> None:
        """Replaces every decision of a selection in one transaction, as imports and combinations write them."""
        self.selection(selection)
        with self.connection:
            for table, decisions in ((THEME_TABLE, themes), (OBJECT_TABLE, objects)):
                self.connection.execute(f"DELETE FROM {table} WHERE selection = ?", (selection,))
                self.connection.executemany(
                    f"INSERT INTO {table} (selection, key, decision) VALUES (?, ?, ?)",
                    ((selection, key, decision.value) for key, decision in decisions.items()),
                )

    @one_at_a_time
    def create_with(self, name: str, themes: dict[str, Decision], objects: dict[str, Decision]) -> Selection:
        """Creates a selection that starts with the given decisions; nothing is created if writing fails."""
        created = self.create(name)
        try:
            self.replace(created.identifier, themes, objects)
        except sqlite3.Error:
            self.delete(created.identifier)
            raise
        return created

    @one_at_a_time
    def copy(self, source: int, name: str) -> Selection:
        """Creates a selection with the decisions and export settings of ``source``."""
        self.selection(source)
        created = self.create_with(name, self.theme_decisions(source), self.object_decisions(source))
        settings = self.export_settings(source)
        if settings is not None:
            self.save_export_settings(created.identifier, settings)
        return created

    @one_at_a_time
    def move_theme_decisions(self, old: str, new: str | None) -> None:
        """Moves every selection's decision on theme ``old`` to theme ``new``, or drops them for ``None``.

        Runs as one transaction; a selection's own decision on ``new`` gives way to the moved one.
        """
        with self.connection:
            if new is not None:
                self.connection.execute(
                    f"DELETE FROM {THEME_TABLE} WHERE key = ? AND selection IN "
                    f"(SELECT selection FROM {THEME_TABLE} WHERE key = ?)",
                    (new, old),
                )
                self.connection.execute(f"UPDATE {THEME_TABLE} SET key = ? WHERE key = ?", (new, old))
            else:
                self.connection.execute(f"DELETE FROM {THEME_TABLE} WHERE key = ?", (old,))

    @one_at_a_time
    def forget_object(self, key: str) -> None:
        """Drops every selection's decision on object ``key``, for an object that stops existing."""
        with self.connection:
            self.connection.execute(f"DELETE FROM {OBJECT_TABLE} WHERE key = ?", (key,))

    @one_at_a_time
    def export_settings(self, selection: int) -> ExportSettings | None:
        """How the selection was last set up for export, or ``None`` before its first setup."""
        self.selection(selection)
        row = self.connection.execute(
            "SELECT settings FROM export_settings WHERE selection = ?", (selection,)
        ).fetchone()
        return None if row is None else ExportSettings.model_validate_json(row[0])

    @one_at_a_time
    def save_export_settings(self, selection: int, settings: ExportSettings) -> None:
        self.selection(selection)
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO export_settings (selection, settings) VALUES (?, ?)",
                (selection, settings.model_dump_json()),
            )

    @one_at_a_time
    def set_objects(self, selection: int, changes: dict[str, Decision | None]) -> dict[str, Decision | None]:
        return self._apply(OBJECT_TABLE, selection, changes)

    @one_at_a_time
    def set_themes(self, selection: int, changes: dict[str, Decision | None]) -> dict[str, Decision | None]:
        for decision in changes.values():
            if decision is not None and decision not in THEME_DECISIONS:
                raise InvalidThemeDecisionError(decision)
        return self._apply(THEME_TABLE, selection, changes)

    @one_at_a_time
    def _restore(self, table: str, selection: int, reversals: dict[str, Reversal]) -> RestoreOutcome:
        """Puts back earlier decisions as an undo does, keeping every decision that changed again since."""
        current = self._decisions(table, selection)
        restored = tuple(key for key, reversal in reversals.items() if current.get(key) == reversal.expected)
        skipped = tuple(key for key in reversals if key not in restored)
        self._apply(table, selection, {key: reversals[key].restore for key in restored})
        return RestoreOutcome(restored=restored, skipped=skipped)

    @one_at_a_time
    def restore_objects(self, selection: int, reversals: dict[str, Reversal]) -> RestoreOutcome:
        return self._restore(OBJECT_TABLE, selection, reversals)

    @one_at_a_time
    def restore_themes(self, selection: int, reversals: dict[str, Reversal]) -> RestoreOutcome:
        for reversal in reversals.values():
            if reversal.restore is not None and reversal.restore not in THEME_DECISIONS:
                raise InvalidThemeDecisionError(reversal.restore)
        return self._restore(THEME_TABLE, selection, reversals)
