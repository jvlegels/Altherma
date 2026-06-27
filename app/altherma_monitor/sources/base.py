from __future__ import annotations

from abc import ABC, abstractmethod

from altherma_monitor.models import SensorReading, SourceHealth


class DataSource(ABC):
    name: str

    @abstractmethod
    async def connect(self) -> None: ...

    @abstractmethod
    async def read_once(self) -> list[SensorReading]: ...

    @abstractmethod
    async def close(self) -> None: ...

    @abstractmethod
    def health(self) -> SourceHealth: ...
