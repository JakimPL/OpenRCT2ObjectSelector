import sqlite3
from pathlib import Path
from typing import Final

BUSY_TIMEOUT_SECONDS: Final = 10.0


def open_database(database: Path, schema: str) -> sqlite3.Connection:
    """Opens a store's SQLite file with its tables, creating the folder and file on first use.

    The connection may be shared by the web server's threads, enforces foreign keys, and uses write-ahead logging
    so other programs can read the file while the server writes. A writer waits up to ``BUSY_TIMEOUT_SECONDS``
    for a busy file.
    """
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database, timeout=BUSY_TIMEOUT_SECONDS, check_same_thread=False)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.executescript(schema)
    return connection
