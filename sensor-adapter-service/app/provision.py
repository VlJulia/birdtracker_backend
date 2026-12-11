"""Подготовка трекера: python -m app.provision [--device-id 0a1b2c3d]"""

import argparse
import asyncio
import sys

from app.core.database import engine, start_database
from app.core.device_keys import DeviceAlreadyProvisionedError, provision_device


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Выдать трекеру device_id и ключ подписи"
    )
    parser.add_argument(
        "--device-id", help="8 hex-символов; без него выбирается свободный случайный"
    )
    args = parser.parse_args(argv)

    try:
        device_id, key = asyncio.run(_provision(args.device_id))
    except (ValueError, DeviceAlreadyProvisionedError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1

    print(f"device_id: {device_id}")
    print(f"key: {key.hex()}")
    return 0


async def _provision(device_id: str | None) -> tuple[str, bytes]:
    try:
        await start_database()
        return await provision_device(device_id)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
