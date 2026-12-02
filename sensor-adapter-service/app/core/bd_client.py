import os

import httpx

# Ссылка на API web-сервиса
WEB_API_URL = os.getenv("WEB_API_URL", "http://web:8000/api/v1")
TIMEOUT = 5.0


async def fetch_commands_for_sensor(sensor_id: int) -> list[dict]:
    """
    Запрашивает команды для устройства
    """
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.get(
            f"{WEB_API_URL}/command-status/", params={"sensor_id": sensor_id}
        )
        resp.raise_for_status()
        return resp.json()


async def mark_command_sent(command_status_id: int) -> bool:
    """Отмечает команду как отправленную"""
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.put(
            f"{WEB_API_URL}/command-status/sent/{command_status_id}"
        )
        return resp.status_code == 200


async def mark_command_done(command_status_id: int) -> bool:
    """Отмечает команду как выполненную"""
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.put(
            f"{WEB_API_URL}/command-status/done/{command_status_id}"
        )
        return resp.status_code == 200
