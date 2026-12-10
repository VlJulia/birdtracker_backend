from logging import getLogger

from sqlalchemy import insert

from app.adapters.protocol_types import DataPayload, MainDataRecord, ParsedPacket
from app.core.database import engine
from app.core.models import SensorMessage

logger = getLogger(__name__)


async def save_messages_old(device_id: str, messages: list[dict]) -> int:
    to_insert = [
        {
            "device_id": device_id,
            "timestamp": m["timestamp"],
            "latitude": m["latitude"],
            "longitude": m["longitude"],
            "data": m,
        }
        for m in messages
    ]

    async with engine.begin() as conn:
        await conn.execute(insert(SensorMessage), to_insert)

    return len(to_insert)


async def save_messages(packet: ParsedPacket) -> int:
    if packet.header.type != 0x01:
        return 0

    payload: DataPayload = packet.payload
    to_insert = []

    for record in payload.records:
        lat = None
        lon = None
        if isinstance(record, MainDataRecord):
            lat = record.lat / 10_000_000.0
            lon = record.lon / 10_000_000.0
        data_dict = record.model_dump()

        to_insert.append(
            {
                "device_id": packet.header.device_id,
                "timestamp": record.rtc,
                "latitude": lat,
                "longitude": lon,
                "data": data_dict,
            }
        )
    logger.info(f"insert {to_insert}")

    if not to_insert:
        return 0

    # Bulk insert
    async with engine.begin() as conn:
        await conn.execute(insert(SensorMessage), to_insert)

    return len(to_insert)
