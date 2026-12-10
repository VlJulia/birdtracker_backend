import struct
from logging import getLogger
from typing import Any

from app.adapters.action_handler import ActionHandler
from app.adapters.binary_protocol import BinaryProtocolParser
from app.core.bd_client import get_sensor
from app.core.services import save_messages

logger = getLogger(__name__)


class SensorProtocolAdapterOLD:
    """
    Высокоуровневый адаптер: принимает бинарный пакет, проверяет,
    парсит и сохраняет сообщения в БД.
    """

    def __init__(self):
        self._parser = BinaryProtocolParser()

    async def process_packet(self, raw: bytes, prot: str = "") -> dict[str, Any]:
        parsed = self._parser.parse_packet(raw, prot)
        saved = await save_messages(parsed["device_id"], parsed["messages"])
        return {"device_id": parsed["device_id"], "saved_messages": saved}


class SensorProtocolAdapter:
    def __init__(self):
        self._parser = BinaryProtocolParser()
        self._action_handler = ActionHandler()  # только действия по командам

    async def process_packet(self, data: bytes) -> bytes | None:
        """
        Возвращает бинарный ответ bytes
        """
        try:
            packet = self._parser.parse_packet(data)
            logger.info(f"Постучался id: {packet.header.device_id}")

            verif = await get_sensor(packet.header.device_id)

            if not verif:
                logger.warning("Неизвестный id устройства")
                return None

            if packet.header.type == 0x01:
                saved_count = await save_messages(packet)
                logger.info(
                    f"Сохранено {saved_count} записей от {packet.header.device_id}"
                )

                if packet.header.is_last:
                    return self._build_data_ack(packet)
                return None

            elif packet.header.type == 0x10:  # запрос дейсвтия
                return await self._action_handler.handle_action_request(packet)

            elif packet.header.type == 0x12:  # результат команды
                return await self._action_handler.handle_command_result(packet)

            else:
                logger.warning(f"Неизвестный тип пакета: {packet.header.type}")
                return None

        except Exception as e:
            logger.error(f"Ошибка обработки пакета: {e}")
            return None

    def _build_data_ack(self, packet) -> bytes:
        """Собирает 0x02 (ACK данных)"""
        payload = struct.pack(
            "<BI",
            packet.payload.stream_id,
            packet.payload.first_id + len(packet.payload.records),
        )

        header = struct.pack(
            "<BBB4sHHH",
            packet.header.version,
            0x02,  # type (ACK данных)
            0,  # flags
            bytes.fromhex(packet.header.device_id),
            packet.header.session_key,
            packet.header.msg_number,
            len(payload),
        )
        body = header + payload  # + подпись
        # TODO: HMAC
        return body + b"\x00\x00\x00\x00"
