"""
PostgreSQL database manager for ActivityMonitor.
Saves keyboard events, mouse events, screenshots, and session reports.
"""

import logging
import socket
from datetime import datetime
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

DB_CONFIG = {
    "host":     "192.168.29.44",
    "port":     5432,
    "database": "activitymonitor",
    "user":     "activityuser",
    "password": "activity123",
}

MACHINE_NAME = socket.gethostname()

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS keyboard_events (
    id            SERIAL PRIMARY KEY,
    timestamp     TIMESTAMP NOT NULL,
    key           VARCHAR(100),
    event_type    VARCHAR(20),
    machine_name  VARCHAR(255),
    created_at    TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mouse_events (
    id            SERIAL PRIMARY KEY,
    timestamp     TIMESTAMP NOT NULL,
    x             INTEGER,
    y             INTEGER,
    button        VARCHAR(50),
    event_type    VARCHAR(20),
    machine_name  VARCHAR(255),
    created_at    TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS screenshots (
    id            SERIAL PRIMARY KEY,
    timestamp     TIMESTAMP NOT NULL,
    file_path     TEXT,
    machine_name  VARCHAR(255),
    created_at    TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS session_reports (
    id              SERIAL PRIMARY KEY,
    session_start   TIMESTAMP NOT NULL,
    session_end     TIMESTAMP NOT NULL,
    total_keyboard  INTEGER DEFAULT 0,
    total_mouse     INTEGER DEFAULT 0,
    screenshot_path TEXT,
    report_file     TEXT,
    intervals_json  TEXT,
    machine_name    VARCHAR(255),
    created_at      TIMESTAMP DEFAULT NOW()
);
"""


class DBManager:
    def __init__(self):
        self._conn = None
        self._connect()

    def _connect(self):
        try:
            import psycopg2
            self._conn = psycopg2.connect(**DB_CONFIG)
            self._conn.autocommit = False
            self._create_tables()
            logger.info("PostgreSQL connected and tables ready")
        except ImportError:
            logger.warning("psycopg2 not installed — DB save disabled. Run: pip install psycopg2-binary")
            self._conn = None
        except Exception as e:
            logger.warning(f"PostgreSQL connection failed — DB save disabled: {e}")
            self._conn = None

    def _create_tables(self):
        if not self._conn:
            return
        try:
            with self._conn.cursor() as cur:
                cur.execute(CREATE_TABLES_SQL)
            self._conn.commit()
        except Exception as e:
            logger.error(f"Failed to create tables: {e}")
            self._conn.rollback()

    def _ensure_connection(self) -> bool:
        if not self._conn:
            return False
        try:
            self._conn.cursor().execute("SELECT 1")
            return True
        except Exception:
            self._connect()
            return self._conn is not None

    def save_keyboard_event(self, timestamp: str, key: str, event_type: str):
        if not self._ensure_connection():
            return
        try:
            with self._conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO keyboard_events (timestamp, key, event_type, machine_name) VALUES (%s, %s, %s, %s)",
                    (timestamp, key, event_type, MACHINE_NAME)
                )
            self._conn.commit()
        except Exception as e:
            logger.error(f"DB keyboard save failed: {e}")
            self._conn.rollback()

    def save_mouse_event(self, timestamp: str, x: int, y: int, button: str, event_type: str):
        if not self._ensure_connection():
            return
        try:
            with self._conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO mouse_events (timestamp, x, y, button, event_type, machine_name) VALUES (%s, %s, %s, %s, %s, %s)",
                    (timestamp, x, y, button, event_type, MACHINE_NAME)
                )
            self._conn.commit()
        except Exception as e:
            logger.error(f"DB mouse save failed: {e}")
            self._conn.rollback()

    def save_screenshot(self, timestamp: str, file_path: str):
        if not self._ensure_connection():
            return
        try:
            with self._conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO screenshots (timestamp, file_path, machine_name) VALUES (%s, %s, %s)",
                    (timestamp, file_path, MACHINE_NAME)
                )
            self._conn.commit()
        except Exception as e:
            logger.error(f"DB screenshot save failed: {e}")
            self._conn.rollback()

    def save_session_report(self, session_start: datetime, session_end: datetime,
                             total_keyboard: int, total_mouse: int,
                             screenshot_path: str, report_file: str, intervals_json: str):
        if not self._ensure_connection():
            return
        try:
            with self._conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO session_reports
                       (session_start, session_end, total_keyboard, total_mouse,
                        screenshot_path, report_file, intervals_json, machine_name)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                    (session_start, session_end, total_keyboard, total_mouse,
                     screenshot_path, report_file, intervals_json, MACHINE_NAME)
                )
            self._conn.commit()
        except Exception as e:
            logger.error(f"DB session report save failed: {e}")
            self._conn.rollback()

    def close(self):
        if self._conn:
            try:
                self._conn.close()
            except Exception:
                pass
