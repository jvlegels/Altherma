import uvicorn

from altherma_monitor.config import Settings

settings = Settings()
uvicorn.run("altherma_monitor.app:app", host=settings.bind_host, port=settings.bind_port, reload=False)
