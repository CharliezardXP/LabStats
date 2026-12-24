"""Shared database code. Everything is stored in one SQLite file: stats.db"""
import sqlite3
from datetime import datetime, timezone

DB_FILE = "stats.db"


def connect():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS member_events (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            username TEXT,
            event TEXT,          -- 'join' or 'leave'
            ts TEXT              -- UTC time, ISO format
        )""")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS member_counts (
            id INTEGER PRIMARY KEY,
            count INTEGER,
            ts TEXT
        )""")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY,
            channel TEXT,
            user_id INTEGER,
            ts TEXT
        )""")
    # Everyone who was in the server last time the bot looked.
    # Used to spot who joined or left while the bot was offline.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS known_members (
            user_id INTEGER PRIMARY KEY,
            username TEXT
        )""")
    # Small key/value store, e.g. when the bot was last online.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS state (
            key TEXT PRIMARY KEY,
            value TEXT
        )""")

    # Upgrade databases made by the first version of the bot.
    columns = [row[1] for row in conn.execute("PRAGMA table_info(messages)")]
    if "message_id" not in columns:
        conn.execute("ALTER TABLE messages ADD COLUMN message_id INTEGER")
    if "channel_id" not in columns:
        conn.execute("ALTER TABLE messages ADD COLUMN channel_id INTEGER")
    # Stops the same message from being counted twice.
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS messages_message_id ON messages(message_id)")
    conn.commit()
    return conn


def now():
    return datetime.now(timezone.utc).isoformat()


def get_state(conn, key):
    row = conn.execute("SELECT value FROM state WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def set_state(conn, key, value):
    conn.execute("INSERT OR REPLACE INTO state (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
