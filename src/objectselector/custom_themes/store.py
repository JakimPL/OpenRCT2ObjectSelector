import sqlite3
import threading
from pathlib import Path
from typing import Final

from objectselector.custom_themes.keys import token_of
from objectselector.custom_themes.model import CustomTheme, MembershipReversal
from objectselector.database import open_database
from objectselector.decisions.model import RestoreOutcome
from objectselector.errors import CustomThemeExistsError, UnknownCustomThemeError

SCHEMA: Final = """
CREATE TABLE IF NOT EXISTS custom_themes (
    token TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    icon TEXT
);
CREATE TABLE IF NOT EXISTS custom_theme_members (
    theme TEXT NOT NULL REFERENCES custom_themes(token) ON DELETE CASCADE,
    member TEXT NOT NULL,
    position INTEGER NOT NULL,
    PRIMARY KEY (theme, member)
);
"""


class CustomThemeStore:
    """The themes the user made, kept with the user's own work so a catalog rebuild never touches them.

    Members are stored by object key, the identity a park file uses, so they survive re-indexing and moved files.
    The web server calls the store from several threads at once, so every method takes the store's lock.
    """

    def __init__(self, database: Path) -> None:
        self.lock = threading.RLock()
        self.connection = open_database(database, SCHEMA)

    def close(self) -> None:
        with self.lock:
            self.connection.close()

    def themes(self) -> list[CustomTheme]:
        """Every theme of yours, by name."""
        with self.lock:
            rows = self.connection.execute(
                "SELECT token, name, icon FROM custom_themes ORDER BY name COLLATE NOCASE"
            ).fetchall()
            members = self.connection.execute(
                "SELECT theme, member FROM custom_theme_members ORDER BY theme, position"
            ).fetchall()
        by_theme: dict[str, list[str]] = {}
        for theme, member in members:
            by_theme.setdefault(theme, []).append(member)
        return [
            CustomTheme(token=token, name=name, icon=icon, members=tuple(by_theme.get(token, [])))
            for token, name, icon in rows
        ]

    def theme(self, key: str) -> CustomTheme:
        token = self.existing_token(key)
        with self.lock:
            name, icon = self.connection.execute(
                "SELECT name, icon FROM custom_themes WHERE token = ?", (token,)
            ).fetchone()
            members = self.connection.execute(
                "SELECT member FROM custom_theme_members WHERE theme = ? ORDER BY position", (token,)
            ).fetchall()
        return CustomTheme(token=token, name=name, icon=icon, members=tuple(member for (member,) in members))

    def existing_token(self, key: str) -> str:
        """The token behind a key of a theme that exists.

        Raises:
            UnknownCustomThemeError: The key names no theme of yours.
        """
        token = token_of(key)
        with self.lock:
            found = token is not None and (
                self.connection.execute("SELECT 1 FROM custom_themes WHERE token = ?", (token,)).fetchone()
            )
        if token is None or not found:
            raise UnknownCustomThemeError(key)
        return token

    def create(self, theme: CustomTheme) -> CustomTheme:
        """Saves a new theme with its members, as a fresh theme or one taken over from an exported file."""
        try:
            with self.lock, self.connection:
                self.connection.execute(
                    "INSERT INTO custom_themes (token, name, icon) VALUES (?, ?, ?)",
                    (theme.token, theme.name, theme.icon),
                )
                self.connection.executemany(
                    "INSERT INTO custom_theme_members (theme, member, position) VALUES (?, ?, ?)",
                    ((theme.token, member, position) for position, member in enumerate(theme.members)),
                )
        except sqlite3.IntegrityError as error:
            raise CustomThemeExistsError(theme.name) from error
        return theme

    def rename(self, key: str, name: str) -> CustomTheme:
        token = self.existing_token(key)
        try:
            with self.lock, self.connection:
                self.connection.execute("UPDATE custom_themes SET name = ? WHERE token = ?", (name, token))
        except sqlite3.IntegrityError as error:
            raise CustomThemeExistsError(name) from error
        return self.theme(key)

    def delete(self, key: str) -> None:
        token = self.existing_token(key)
        with self.lock, self.connection:
            self.connection.execute("DELETE FROM custom_themes WHERE token = ?", (token,))

    def set_icon(self, key: str, icon: str | None) -> CustomTheme:
        token = self.existing_token(key)
        with self.lock, self.connection:
            self.connection.execute("UPDATE custom_themes SET icon = ? WHERE token = ?", (icon, token))
        return self.theme(key)

    def change_members(self, key: str, changes: dict[str, bool]) -> dict[str, bool]:
        """Adds (``True``) or removes (``False``) objects in one transaction; returns who was a member before.

        Added objects go after the current last member, in the order given.
        """
        token = self.existing_token(key)
        with self.lock, self.connection:
            current = set(self.theme(key).members)
            previous = {member: member in current for member in changes}
            (last,) = self.connection.execute(
                "SELECT COALESCE(MAX(position), -1) FROM custom_theme_members WHERE theme = ?", (token,)
            ).fetchone()
            for member, wanted in changes.items():
                if wanted and member not in current:
                    last += 1
                    self.connection.execute(
                        "INSERT INTO custom_theme_members (theme, member, position) VALUES (?, ?, ?)",
                        (token, member, last),
                    )
                    current.add(member)
                elif not wanted and member in current:
                    self.connection.execute(
                        "DELETE FROM custom_theme_members WHERE theme = ? AND member = ?", (token, member)
                    )
                    current.discard(member)
        return previous

    def restore_members(self, key: str, reversals: dict[str, MembershipReversal]) -> RestoreOutcome:
        """Undoes membership changes, keeping every object whose membership changed again since."""
        with self.lock:
            current = set(self.theme(key).members)
            restored = tuple(
                member for member, reversal in reversals.items() if (member in current) == reversal.expected
            )
            skipped = tuple(member for member in reversals if member not in restored)
            self.change_members(key, {member: reversals[member].restore for member in restored})
        return RestoreOutcome(restored=restored, skipped=skipped)
