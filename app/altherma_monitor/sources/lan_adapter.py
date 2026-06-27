from __future__ import annotations

from datetime import datetime, timezone

import httpx

from altherma_monitor.config import Settings
from altherma_monitor.models import SensorKind, SensorReading, SourceHealth
from altherma_monitor.sources.base import DataSource


class LanAdapterSource(DataSource):
    name = "lan_adapter"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client = httpx.AsyncClient(base_url=settings.lan_adapter_url, timeout=5)
        self._health = SourceHealth(name=self.name)

    async def connect(self) -> None:
        self._health.connected = True

    async def read_once(self) -> list[SensorReading]:
        # BRP069A6x installations differ; keep this generic and read-only.
        response = await self._client.get("/")
        text = response.text[:1000]
        self._health.connected = True
        self._health.last_success = datetime.now(timezone.utc)
        self._health.raw_diagnostics = {"status_code": response.status_code, "body_preview": text}
        return [SensorReading(key="lan_adapter_http_status", value=response.status_code, kind=SensorKind.STATUS, source=self.name, raw=text)]

    async def close(self) -> None:
        await self._client.aclose()
        self._health.connected = False

    def health(self) -> SourceHealth:
        return self._health
