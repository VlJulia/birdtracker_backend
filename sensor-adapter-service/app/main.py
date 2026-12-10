import asyncio
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.api.http_endpoints import router as http_router
from app.config.settings import settings
from app.core.database import start_database
from app.core.logs import init_logging
from app.routers import sensors_messages


async def test_web_connection():
    url = f"{os.getenv('WEB_URL')}/birds/get_data"  #  ПРОВЕРКА
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.get(url)
            return {
                "status": "success",
                "web_response_status": response.status_code,
                "web_response_body": response.text[:100],
            }
    except httpx.RequestError as exc:
        return {"status": "error", "message": f"Не удалось подключиться {exc}"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_logging()
    await start_database()
    await test_web_connection()
    # --- TCP server -----------------------------------------------------------
    stop_event = None
    tcp_task = None
    if settings.ENABLE_TCP_SERVER:
        from app.api.tcp_server import run_tcp_server

        loop = asyncio.get_event_loop()
        stop_event = asyncio.Event()
        tcp_task = loop.create_task(
            run_tcp_server(settings.APP_HOST, settings.APP_TCP_PORT, stop_event)
        )

    # --- UDP server -----------------------------------------------------------
    udp_stop_event = None
    udp_task = None

    if settings.ENABLE_UDP_SERVER:
        from app.api.udp_server import run_udp_server

        loop = asyncio.get_event_loop()
        udp_stop_event = asyncio.Event()
        udp_task = loop.create_task(
            run_udp_server(settings.APP_HOST, settings.APP_UDP_PORT, udp_stop_event)
        )

    yield

    if settings.ENABLE_TCP_SERVER:
        stop_event.set()
        await tcp_task

    if settings.ENABLE_UDP_SERVER and udp_stop_event:
        udp_stop_event.set()
        await udp_task


app = FastAPI(title="Sensor Adapter Service", lifespan=lifespan)
app.include_router(http_router, prefix="/api/v1")
app.include_router(sensors_messages.router, prefix="/api/v1/sensors_messages")
