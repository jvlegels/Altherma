from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from altherma_monitor.config import Settings


def evaluate_alerts(latest: dict[str, dict[str, Any]], settings: Settings) -> list[dict[str, str]]:
    alerts: list[dict[str, str]] = []
    now = datetime.now(timezone.utc)
    for key, row in latest.items():
        try:
            age = (now - datetime.fromisoformat(row["timestamp"])).total_seconds()
        except Exception:
            age = 0
        if age > settings.alert_missing_after_seconds:
            alerts.append({"level": "warning", "key": key, "message": f"No recent value for {key} ({age:.0f}s old)"})
        if row.get("kind") == "temperature" and row.get("value") not in (None, ""):
            try:
                value = float(row["value"])
            except ValueError:
                continue
            if value < settings.alert_temperature_min_c or value > settings.alert_temperature_max_c:
                alerts.append({"level": "critical", "key": key, "message": f"Temperature {key} out of range: {value} °C"})
    return alerts
