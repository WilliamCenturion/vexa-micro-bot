"""SQLite-backed bot state for signal idempotency and risk controls.

For production hosting, configure BOT_STATE_DB on durable storage. Ephemeral
container filesystems do not provide restart-safe persistence.
"""
from __future__ import annotations
import math
import sqlite3
from contextlib import closing
from datetime import datetime, timezone


class SQLiteStateStore:
    def __init__(self, path: str):
        if not path:
            raise ValueError("A state database path is required")
        self.path = path
        with closing(self._connect()) as db:
            with db:
                db.execute("""CREATE TABLE IF NOT EXISTS processed_signals (
                    signal_key TEXT PRIMARY KEY,
                    processed_at TEXT NOT NULL
                )""")
                db.execute("""CREATE TABLE IF NOT EXISTS closed_trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    realized_pnl REAL NOT NULL,
                    closed_at TEXT NOT NULL
                )""")
                db.execute("""CREATE TABLE IF NOT EXISTS bot_controls (
                    control_key TEXT PRIMARY KEY,
                    control_value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )""")

    def _connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def is_signal_processed(self, key: str) -> bool:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT 1 FROM processed_signals WHERE signal_key = ?", (key,)
            ).fetchone()
        return row is not None

    def mark_signal_processed(self, key: str) -> None:
        with closing(self._connect()) as db:
            with db:
                db.execute(
                    "INSERT OR IGNORE INTO processed_signals(signal_key, processed_at) VALUES (?, ?)",
                    (key, datetime.now(timezone.utc).isoformat()),
                )

    def record_closed_trade(self, realized_pnl: float) -> None:
        value = float(realized_pnl)
        if not math.isfinite(value):
            raise ValueError("realized_pnl must be finite")
        with closing(self._connect()) as db:
            with db:
                db.execute(
                    "INSERT INTO closed_trades(realized_pnl, closed_at) VALUES (?, ?)",
                    (value, datetime.now(timezone.utc).isoformat()),
                )

    def daily_realized_pnl(self) -> float:
        day = datetime.now(timezone.utc).date().isoformat()
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT COALESCE(SUM(realized_pnl), 0) FROM closed_trades "
                "WHERE substr(closed_at, 1, 10) = ?", (day,)
            ).fetchone()
        return float(row[0])

    def consecutive_losses(self) -> int:
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT realized_pnl FROM closed_trades ORDER BY id DESC"
            ).fetchall()
        count = 0
        for (pnl,) in rows:
            if float(pnl) >= 0:
                break
            count += 1
        return count

    def kill_switch_enabled(self) -> bool:
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT control_value FROM bot_controls WHERE control_key = 'kill_switch'"
            ).fetchone()
        return row is not None and row[0] == "true"

    def set_kill_switch(self, enabled: bool) -> None:
        with closing(self._connect()) as db:
            with db:
                db.execute(
                    "INSERT INTO bot_controls(control_key, control_value, updated_at) "
                    "VALUES ('kill_switch', ?, ?) ON CONFLICT(control_key) DO UPDATE SET "
                    "control_value=excluded.control_value, updated_at=excluded.updated_at",
                    ("true" if enabled else "false", datetime.now(timezone.utc).isoformat()),
                )
