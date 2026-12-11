import secrets

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.database import SessionLocal
from app.core.models import DeviceKey

KEY_BYTES = 32
DEVICE_ID_BYTES = 4
# Так читается пустая или стёртая память: не спутать с неподготовленным трекером
RESERVED_DEVICE_IDS = frozenset({"00000000", "ffffffff"})
RANDOM_ID_ATTEMPTS = 10


class DeviceAlreadyProvisionedError(Exception):
    pass


async def get_device_key(device_id: str) -> bytes | None:
    """Ключ трекера; device_id — hex в нижнем регистре, как даёт bytes.hex()."""
    async with SessionLocal() as session:
        return await session.scalar(
            select(DeviceKey.key).where(DeviceKey.device_id == device_id)
        )


async def provision_device(device_id: str | None = None) -> tuple[str, bytes]:
    """Выдаёт ключ новому трекеру; без device_id выбирает свободный случайный."""
    key = secrets.token_bytes(KEY_BYTES)

    if device_id is not None:
        device_id = _normalize_device_id(device_id)
        await _insert_device_key(device_id, key)
        return device_id, key

    for _ in range(RANDOM_ID_ATTEMPTS):
        candidate = secrets.token_hex(DEVICE_ID_BYTES)
        if candidate in RESERVED_DEVICE_IDS:
            continue
        try:
            await _insert_device_key(candidate, key)
        except DeviceAlreadyProvisionedError:
            continue
        return candidate, key

    raise RuntimeError("Не удалось подобрать свободный device_id")


def _normalize_device_id(device_id: str) -> str:
    try:
        raw = bytes.fromhex(device_id)
    except ValueError:
        raise ValueError(f"device_id должен быть в hex: {device_id!r}") from None

    if len(raw) != DEVICE_ID_BYTES:
        raise ValueError(
            f"device_id должен занимать {DEVICE_ID_BYTES} байта: {device_id!r}"
        )

    normalized = raw.hex()
    if normalized in RESERVED_DEVICE_IDS:
        raise ValueError(f"device_id {normalized} зарезервирован")
    return normalized


async def _insert_device_key(device_id: str, key: bytes) -> None:
    async with SessionLocal() as session:
        session.add(DeviceKey(device_id=device_id, key=key))
        try:
            await session.commit()
        except IntegrityError:
            raise DeviceAlreadyProvisionedError(
                f"device_id {device_id} уже выдан"
            ) from None
