from __future__ import annotations

import math
import random
from datetime import datetime, timezone

from altherma_monitor.models import SourceHealth
from altherma_monitor.parsers.x10a import parse_key_value_frame
from altherma_monitor.sources.base import DataSource


class SimulatorSource(DataSource):
    name = "simulator"

    def __init__(self) -> None:
        self._start = datetime.now(timezone.utc)
        self._health = SourceHealth(name=self.name, connected=False)
        self._rng = random.Random(42)

    async def connect(self) -> None:
        self._health.connected = True
        self._health.last_success = datetime.now(timezone.utc)

    async def read_once(self):
        elapsed = (datetime.now(timezone.utc) - self._start).total_seconds()
        lwt = 33 + 4 * math.sin(elapsed / 90)
        rwt = lwt - 4.2 + self._rng.uniform(-0.2, 0.2)
        outdoor = 7 + 3 * math.sin(elapsed / 300)
        flow = 13.5 + self._rng.uniform(-0.6, 0.6)
        compressor = "running" if int(elapsed / 180) % 2 == 0 else "idle"
        power = 1050 if compressor == "running" else 90
        frame = f"LWT={lwt:.1f};RWT={rwt:.1f};OUTDOOR={outdoor:.1f};FLOW={flow:.1f};PUMP=on;COMPRESSOR={compressor};MODE=heating;POWER={power};ENERGY_TODAY={elapsed * power / 3600000:.3f};ERROR="
        readings = parse_key_value_frame(frame, source=self.name)
        self._health.connected = True
        self._health.last_success = datetime.now(timezone.utc)
        self._health.raw_diagnostics = {"last_frame": frame, "readings": len(readings)}
        return readings

    async def close(self) -> None:
        self._health.connected = False

    def health(self) -> SourceHealth:
        return self._health
