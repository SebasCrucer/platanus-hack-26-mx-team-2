"""SQLite connection + schema. Demo persistence (doc §8): SQLite, keys encrypted.
No ORM — stdlib sqlite3 keeps deps light."""
import sqlite3

def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS mcp_connections (
            server_id   TEXT PRIMARY KEY,
            command     TEXT NOT NULL,
            args_json   TEXT NOT NULL,
            api_key_enc TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS policy_rules (
            tool            TEXT PRIMARY KEY,
            sensitive_json  TEXT NOT NULL,
            requirement     TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS traces (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            task       TEXT NOT NULL,
            blocked    INTEGER NOT NULL,
            trace_json TEXT NOT NULL
        );
    """)
    conn.commit()
