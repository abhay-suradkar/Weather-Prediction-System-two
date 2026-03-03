"""
database.py — SQLite setup
Creates  aether/backend/weather.db  on first run.
Open that file in DB Browser for SQLite to inspect all tables.
"""

import sqlite3
import os

# The .db file lives inside the backend/ folder
DB_PATH = os.path.join(os.path.dirname(__file__), "weather.db")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # rows behave like dicts
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create all 7 tables if they don't exist yet."""
    conn = get_db()
    cur  = conn.cursor()

    # ── 1. users ────────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    NOT NULL UNIQUE,
            email       TEXT    NOT NULL UNIQUE,
            password    TEXT    NOT NULL,
            created_at  TEXT    DEFAULT (datetime('now')),
            last_login  TEXT    DEFAULT NULL
        )
    """)

    # ── 2. locations ────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS locations (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL,
            city         TEXT    NOT NULL,
            country      TEXT    NOT NULL DEFAULT '',
            country_code TEXT    NOT NULL DEFAULT '',
            lat          REAL    NOT NULL,
            lon          REAL    NOT NULL,
            is_favourite INTEGER NOT NULL DEFAULT 0,
            added_at     TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            UNIQUE (user_id, city, country)
        )
    """)

    # ── 3. search_history ───────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS search_history (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL,
            city         TEXT    NOT NULL,
            country      TEXT    DEFAULT NULL,
            searched_at  TEXT    DEFAULT (datetime('now')),
            result_found INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # ── 4. weather_cache ────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS weather_cache (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            city_key      TEXT    NOT NULL UNIQUE,
            city          TEXT    NOT NULL,
            country       TEXT    NOT NULL DEFAULT '',
            lat           REAL,
            lon           REAL,
            weather_json  TEXT    NOT NULL,
            forecast_json TEXT    NOT NULL,
            fetched_at    TEXT    DEFAULT (datetime('now')),
            expires_at    TEXT    NOT NULL
        )
    """)

    # ── 5. weather_history ──────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS weather_history (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            city            TEXT    NOT NULL,
            country         TEXT    NOT NULL DEFAULT '',
            temperature     REAL    NOT NULL,
            feels_like      REAL,
            temp_min        REAL,
            temp_max        REAL,
            humidity        INTEGER,
            pressure        INTEGER,
            wind_speed      REAL,
            wind_direction  INTEGER,
            condition       TEXT,
            condition_code  INTEGER,
            clouds          INTEGER,
            visibility      INTEGER,
            recorded_at     TEXT    DEFAULT (datetime('now'))
        )
    """)

    # ── 6. user_preferences ─────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS user_preferences (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL UNIQUE,
            unit         TEXT    NOT NULL DEFAULT 'metric',
            default_city TEXT    DEFAULT NULL,
            theme        TEXT    NOT NULL DEFAULT 'dark',
            updated_at   TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # ── 7. alerts_log ───────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS alerts_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            city        TEXT    NOT NULL,
            country     TEXT    DEFAULT NULL,
            alert_type  TEXT    NOT NULL,
            message     TEXT    NOT NULL,
            severity    TEXT    NOT NULL DEFAULT 'moderate',
            is_read     INTEGER NOT NULL DEFAULT 0,
            logged_at   TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()
    print(f"✅  Database ready  →  {DB_PATH}")
    print("    Tables: users | locations | search_history | weather_cache")
    print("            weather_history | user_preferences | alerts_log")
