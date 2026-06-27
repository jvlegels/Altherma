from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path

import serial

from altherma_monitor.config import Settings
from altherma_monitor.models import SourceHealth
from altherma_monitor.parsers.x10a import parse_key_value_frame
from altherma_monitor.sources.base import DataSource


class X10ASerialSource(DataSource):
    name = "x10a_serial"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._serial: serial.Serial | None = None
        self._health = SourceHealth(name=self.name)

    async def connect(self) -> None:
        self._serial = serial.Serial(self.settings.serial_port, self.settings.serial_baudrate, timeout=2)
        self._health.connected = True

    async def read_once(self):
        if not self._serial:
            await self.connect()
        assert self._serial is not None
        line = await asyncio.to_thread(self._serial.readline)
        Path(self.settings.raw_log_path).parent.mkdir(parents=True, exist_ok=True)
        with Path(self.settings.raw_log_path).open("ab") as f:
            f.write(line)
        readings = parse_key_value_frame(line, source=self.name)
        self._health.last_success = datetime.now(timezone.utc)
        self._health.raw_diagnostics = {"last_raw_hex": line.hex(), "parsed_readings": len(readings)}
        return readings

    async def close(self) -> None:
        if self._serial:
            self._serial.close()
        self._health.connected = False

    def health(self) -> SourceHealth:
        return self._health


class P1P2Source(X10ASerialSource):
    name = "p1p2"
