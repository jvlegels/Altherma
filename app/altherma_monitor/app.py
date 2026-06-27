from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from altherma_monitor.alerts import evaluate_alerts
from altherma_monitor.config import Settings, load_settings
from altherma_monitor.sources.base import DataSource
from altherma_monitor.sources.lan_adapter import LanAdapterSource
from altherma_monitor.sources.serial_sources import P1P2Source, X10ASerialSource
from altherma_monitor.sources.simulator import SimulatorSource
from altherma_monitor.storage import ReadingStore


def build_source(settings: Settings) -> DataSource:
    if settings.source == "simulator":
        return SimulatorSource()
    if settings.source == "x10a_serial":
        return X10ASerialSource(settings)
    if settings.source == "p1p2":
        return P1P2Source(settings)
    if settings.source == "lan_adapter":
        return LanAdapterSource(settings)
    raise ValueError(f"Unsupported source {settings.source}")


async def poll_loop(app: FastAPI) -> None:
    settings: Settings = app.state.settings
    source: DataSource = app.state.source
    store: ReadingStore = app.state.store
    while True:
        try:
            readings = await source.read_once()
            await store.add_readings(readings)
        except Exception as exc:
            source.health().last_error = str(exc)
        await asyncio.sleep(settings.poll_interval_seconds)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = load_settings()
    store = ReadingStore(settings.sqlite_path)
    await store.init()
    source = build_source(settings)
    await source.connect()
    app.state.settings = settings
    app.state.store = store
    app.state.source = source
    task = asyncio.create_task(poll_loop(app))
    try:
        yield
    finally:
        task.cancel()
        await source.close()


def create_app() -> FastAPI:
    app = FastAPI(title="Altherma Local Monitor", lifespan=lifespan)
    base = Path(__file__).parent / "web"
    templates = Jinja2Templates(directory=str(base / "templates"))
    app.mount("/static", StaticFiles(directory=str(base / "static")), name="static")

    @app.get("/", response_class=HTMLResponse)
    async def dashboard(request: Request):
        return templates.TemplateResponse("dashboard.html", {"request": request})

    @app.get("/api/readings/current")
    async def current():
        return await app.state.store.latest()

    @app.get("/api/readings/history")
    async def history(key: str | None = None, limit: int = 1000):
        return await app.state.store.history(key, limit)

    @app.get("/api/export.csv", response_class=PlainTextResponse)
    async def export_csv(key: str | None = None):
        return PlainTextResponse(await app.state.store.csv_export(key), media_type="text/csv")

    @app.get("/api/status")
    async def status():
        latest = await app.state.store.latest()
        return {
            "source": app.state.source.health().as_dict(),
            "alerts": evaluate_alerts(latest, app.state.settings),
            "sensor_count": len(latest),
            "read_only": not app.state.settings.enable_control_commands,
        }

    @app.get("/api/events")
    async def events():
        async def stream():
            while True:
                payload = {"current": await app.state.store.latest(), "status": (await status())}
                yield f"data: {json.dumps(payload)}\n\n"
                await asyncio.sleep(2)
        return StreamingResponse(stream(), media_type="text/event-stream")

    return app


app = create_app()
