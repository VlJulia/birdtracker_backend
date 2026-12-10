import struct
from logging import getLogger

from app.adapters.protocol_types import (
    CommandResultPayload,
    ParsedPacket,
)
from app.core.bd_client import (
    fetch_commands_for_sensor,
    mark_command_done,
    mark_command_sent,
)

logger = getLogger(__name__)


class ActionHandler:
    """Обработчик управляющих сообщений (0x10, 0x12)"""

    def __init__(self):
        pass

    async def handle_action_request(self, packet: ParsedPacket):
        """
        весь цикл обработки команды, взять команду из БД, пометить 'sent' и отправить 0x11 - ответ на (0x10)
        """

        logger.info(
            f"Запрос действия от {packet.header.device_id}, fw_version={packet.header.version}"
        )

        # TODO: (hex добавить)
        sensor_id = packet.header.device_id

        commands = await fetch_commands_for_sensor(sensor_id, packet.header.version)

        if not commands:
            response_bytes = self._build_command_response(
                packet, command=0, cmd_id=0, params=b""
            )
            return response_bytes

        # web уже должен отдавать отсортированные
        cmd = commands[0]
        success = await mark_command_sent(
            cmd["id"], packet.header.msg_number, packet.header.session_key
        )
        if not success:
            response_bytes = self._build_command_response(
                packet, command=0, cmd_id=0, params=b""
            )
            return response_bytes

        params = b""

        response_bytes = self._build_command_response(
            packet,
            command=cmd["command_id"],
            cmd_id=cmd["id"],
            params=params,
        )
        logger.info(
            f"трекеру {packet.header.device_id} отправлена команда {cmd['command_id']}"
        )
        return response_bytes

    async def handle_command_result(self, packet: ParsedPacket):
        """
        0x11 (действий нет) в ответ на (0x12).
        """
        payload: CommandResultPayload = packet.payload
        logger.info(
            f"Результат команды {payload.cmd_id} от {packet.header.device_id}: result={payload.result}, error={payload.error}"
        )

        if payload.result == 0:
            await mark_command_done(payload.cmd_id)
        else:
            logger.error(f"Команда {payload.cmd_id} провалена с кодом {payload.error}")

        # следующую команду
        if packet.header.is_next:
            return await self.handle_action_request(packet)
        else:
            response_bytes = self._build_command_response(
                packet, command=0, cmd_id=0, params=b""
            )
            return response_bytes

    def _build_command_response(
        self, packet: ParsedPacket, command: int, cmd_id: int, params: bytes
    ) -> bytes:
        """Собирает бинарный пакет 0x11 (действие есть)"""
        payload = struct.pack("<BI", command, cmd_id) + params

        header = struct.pack(
            "<BBB4sHHH",
            packet.header.version,
            0x11,
            0,  # flags
            bytes.fromhex(packet.header.device_id),
            packet.header.session_key,
            packet.header.msg_number,
            len(payload),
        )

        body = header + payload  # + подпись
        # TODO: надо HMAC подпись!
        signature = b"\x00\x00\x00\x00"
        return body + signature
