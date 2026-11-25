import sqlite3
from typing import Final

SCHEMA: Final = """
CREATE TABLE IF NOT EXISTS theme_members (
    theme TEXT NOT NULL,
    member TEXT NOT NULL,
    PRIMARY KEY (theme, member)
);
"""


class ThemeStore:
    """Which objects each scenery group holds, kept in the catalog database by preferred-copy paths."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.connection.executescript(SCHEMA)

    def replace(self, members: dict[str, set[str]]) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM theme_members")
            self.connection.executemany(
                "INSERT INTO theme_members (theme, member) VALUES (?, ?)",
                ((theme, member) for theme, items in members.items() for member in items),
            )

    def members(self) -> dict[str, set[str]]:
        """Themes with at least one member; empty groups are absent."""
        found: dict[str, set[str]] = {}
        for theme, member in self.connection.execute("SELECT theme, member FROM theme_members"):
            found.setdefault(theme, set()).add(member)
        return found
