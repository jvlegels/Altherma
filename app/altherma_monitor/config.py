from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="ALTHERMA_", extra="ignore")

    source: Literal["simulator", "x10a_serial", "p1p2", "lan_adapter"] = "simulator"
    sqlite_path: str = "data/altherma.sqlite3"
    poll_interval_seconds: float = 5.0
    raw_log_path: str = "data/raw_frames.log"
    serial_port: str = "/dev/ttyUSB0"
    serial_baudrate: int = 9600
    lan_adapter_url: str = "http://192.168.1.50"
    alert_missing_after_seconds: float = 120.0
    alert_temperature_min_c: float = -40.0
    alert_temperature_max_c: float = 95.0
    bind_host: str = "127.0.0.1"
    bind_port: int = 8000
    enable_control_commands: bool = Field(default=False, description="Reserved; read-only by default")


def load_settings(config_file: str | None = None) -> Settings:
    if not config_file:
        return Settings()
    path = Path(config_file)
    data = yaml.safe_load(path.read_text()) or {}
    return Settings(**data)
