from __future__ import annotations

from datetime import datetime, timezone

from altherma_monitor.models import SensorKind, SensorReading

# Starter mapping for simulator/plain debug frames. Real X10A mappings vary by model and firmware.
FIELD_MAP: dict[str, tuple[str, str | None, SensorKind]] = {
    "lwt": ("Leaving water temperature", "°C", SensorKind.TEMPERATURE),
    "rwt": ("Returning water temperature", "°C", SensorKind.TEMPERATURE),
    "outdoor": ("Outdoor temperature", "°C", SensorKind.TEMPERATURE),
    "dhw": ("DHW tank temperature", "°C", SensorKind.TEMPERATURE),
    "flow": ("Water flow", "l/min", SensorKind.FLOW),
    "pump": ("Pump running", None, SensorKind.STATUS),
    "compressor": ("Compressor state", None, SensorKind.STATUS),
    "mode": ("Operating mode", None, SensorKind.STATUS),
    "power": ("Electrical power", "W", SensorKind.POWER),
    "energy_today": ("Energy today", "kWh", SensorKind.ENERGY),
    "error": ("Error code", None, SensorKind.ERROR),
}


def parse_key_value_frame(frame: bytes | str, *, source: str = "x10a_serial") -> list[SensorReading]:
    """Parse a safe text debug frame like ``LWT=34.2;PUMP=1;MODE=heating``.

    This intentionally does not claim to decode Daikin's binary service protocol. It provides a
    tested extension point: add model-specific binary frame decoders beside this function as
    mappings become known from verified hardware captures.
    """
    raw = frame.decode(errors="replace") if isinstance(frame, bytes) else frame
    timestamp = datetime.now(timezone.utc)
    readings: list[SensorReading] = []
    for part in raw.strip().strip(";\r\n").split(";"):
        if not part or "=" not in part:
            continue
        key, value_text = part.split("=", 1)
        key = key.strip().lower()
        value_text = value_text.strip()
        name, unit, kind = FIELD_MAP.get(key, (key.replace("_", " ").title(), None, SensorKind.UNKNOWN))
        value: float | int | str | bool | None
        if value_text.lower() in {"true", "on"}:
            value = True
        elif value_text.lower() in {"false", "off"}:
            value = False
        else:
            try:
                value = int(value_text) if value_text.isdigit() else float(value_text)
            except ValueError:
                value = value_text or None
        readings.append(SensorReading(key=key, name=name, value=value, unit=unit, kind=kind, timestamp=timestamp, source=source, raw=raw))
    return readings
