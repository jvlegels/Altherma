from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class SensorKind(str, Enum):
    TEMPERATURE = "temperature"
    STATUS = "status"
    FLOW = "flow"
    POWER = "power"
    ENERGY = "energy"
    ERROR = "error"
    UNKNOWN = "unknown"


@dataclass(slots=True)
class SensorReading:
    key: str
    value: float | int | str | bool | None
    unit: str | None = None
    kind: SensorKind = SensorKind.UNKNOWN
    name: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source: str = "unknown"
    raw: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "name": self.name or self.key.replace("_", " ").title(),
            "value": self.value,
            "unit": self.unit,
            "kind": self.kind.value,
            "timestamp": self.timestamp.isoformat(),
            "source": self.source,
            "raw": self.raw,
        }


@dataclass(slots=True)
class SourceHealth:
    name: str
    connected: bool = False
    last_success: datetime | None = None
    last_error: str | None = None
    raw_diagnostics: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "connected": self.connected,
            "last_success": self.last_success.isoformat() if self.last_success else None,
            "last_error": self.last_error,
            "raw_diagnostics": self.raw_diagnostics,
        }
