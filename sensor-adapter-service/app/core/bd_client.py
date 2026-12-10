import os

import httpx

WEB_API_URL = os.getenv("WEB_API_URL", "http://web:8000")
TIMEOUT = 5.0


async def fetch_commands_for_sensor(sensor_id: int, version: int) -> list[dict]:
    """
    Запрашивает команды для устройства
    """
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.get(
            f"{WEB_API_URL}/command-status/actual/{sensor_id}",
            params={
                "firmware_id": version,
            },
        )
        resp.raise_for_status()
        return resp.json()


async def mark_command_sent(
    command_status_id: int, msg_number: int, session_key: int
) -> bool:
    """Отмечает команду как отправленную"""

    payload = {"session_key": session_key, "msg_number": msg_number}
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.post(
            f"{WEB_API_URL}/command-status/{command_status_id}/sent",
            json=payload,
        )
        return resp.status_code == 200


async def mark_command_done(command_status_id: int) -> bool:
    """Отмечает команду как выполненную"""
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.post(
            f"{WEB_API_URL}/command-status/{command_status_id}/done"
        )
        return resp.status_code == 200


async def get_sensor(sensor_id: int) -> bool | list[dict]:
    """Ищем сенсор"""
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.get(f"{WEB_API_URL}/sensors/{sensor_id}")
        if resp.status_code == 200:
            return resp.json()
        else:
            return False
