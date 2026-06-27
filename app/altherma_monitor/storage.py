from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path
from typing import Any

import aiosqlite

from altherma_monitor.models import SensorReading


class ReadingStore:
    def __init__(self, sqlite_path: str) -> None:
        self.sqlite_path = sqlite_path

    async def init(self) -> None:
        Path(self.sqlite_path).parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.sqlite_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS readings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    source TEXT NOT NULL,
                    key TEXT NOT NULL,
                    name TEXT,
                    value TEXT,
                    unit TEXT,
                    kind TEXT,
                    raw TEXT
                )
                """
            )
            await db.execute("CREATE INDEX IF NOT EXISTS idx_readings_key_time ON readings(key, timestamp)")
            await db.commit()

    async def add_readings(self, readings: list[SensorReading]) -> None:
        if not readings:
            return
        async with aiosqlite.connect(self.sqlite_path) as db:
            await db.executemany(
                "INSERT INTO readings(timestamp, source, key, name, value, unit, kind, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (r.timestamp.isoformat(), r.source, r.key, r.name, None if r.value is None else str(r.value), r.unit, r.kind.value, r.raw)
                    for r in readings
                ],
            )
            await db.commit()

    async def latest(self) -> dict[str, dict[str, Any]]:
        async with aiosqlite.connect(self.sqlite_path) as db:
            db.row_factory = aiosqlite.Row
            rows = await db.execute_fetchall(
                "SELECT * FROM readings WHERE id IN (SELECT max(id) FROM readings GROUP BY key) ORDER BY key"
            )
            return {row["key"]: dict(row) for row in rows}

    async def history(self, key: str | None = None, limit: int = 1000) -> list[dict[str, Any]]:
        async with aiosqlite.connect(self.sqlite_path) as db:
            db.row_factory = aiosqlite.Row
            if key:
                rows = await db.execute_fetchall("SELECT * FROM readings WHERE key=? ORDER BY id DESC LIMIT ?", (key, limit))
            else:
                rows = await db.execute_fetchall("SELECT * FROM readings ORDER BY id DESC LIMIT ?", (limit,))
            return [dict(row) for row in reversed(rows)]

    async def csv_export(self, key: str | None = None) -> str:
        rows = await self.history(key=key, limit=100000)
        out = StringIO()
        writer = csv.DictWriter(out, fieldnames=["timestamp", "source", "key", "name", "value", "unit", "kind", "raw"])
        writer.writeheader()
        writer.writerows([{k: r.get(k) for k in writer.fieldnames} for r in rows])
        return out.getvalue()
