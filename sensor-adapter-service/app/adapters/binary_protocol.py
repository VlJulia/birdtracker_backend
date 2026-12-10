import struct
from logging import getLogger

from app.adapters.protocol_types import (
    ActionRequestPayload,
    CommandResultPayload,
    DataPayload,
    HealthRecord,
    MainDataRecord,
    PacketHeader,
    ParsedPacket,
    TimeSyncRecord,
)

logger = getLogger(__name__)


class BinaryProtocolParser:
    FMT_HEADER = "<BBB4sHHH"
    SIZE_HEADER = struct.calcsize(FMT_HEADER)  # 13
    SIZE_SIGNATURE = 4

    # Payload
    FMT_DATA_HEADER = "<BIIB"  # stream_id, gap_from, first_id, count
    SIZE_DATA_HEADER = struct.calcsize(FMT_DATA_HEADER)  # 10

    FMT_ACTION_REQ = "<IIBIB"  # fw, cfg_ver, cfg_flags, rej_ver, safe_mode
    SIZE_ACTION_REQ = struct.calcsize(FMT_ACTION_REQ)  # 14

    FMT_CMD_RESULT = "<IBH"  # cmd_id, result, error
    SIZE_CMD_RESULT = struct.calcsize(FMT_CMD_RESULT)  # 7

    FMT_REC_HEALTH = "<IHH"  # rtc, battery, solar
    SIZE_REC_HEALTH = struct.calcsize(FMT_REC_HEALTH)  # 8+1

    FMT_REC_MAIN = (
        "<Iii9hhHH"  # rtc, lat, lon, acc(3), gyro(3), mag(3), temp, batt, solar
    )
    SIZE_REC_MAIN = struct.calcsize(FMT_REC_MAIN)  # 36+1

    FMT_REC_TIME = "<IiB"  # rtc, offset, source
    SIZE_REC_TIME = struct.calcsize(FMT_REC_TIME)  # 9+1

    def parse_packet(self, raw: bytes, secret_key: bytes = b"secret") -> ParsedPacket:
        if len(raw) < self.SIZE_HEADER + self.SIZE_SIGNATURE:
            raise ValueError("Пакет слишком короткий")

        header_bytes = raw[: self.SIZE_HEADER]
        (
            version,
            msg_type,
            flags,
            device_id_bytes,
            session_key,
            msg_number,
            payload_len,
        ) = struct.unpack(self.FMT_HEADER, header_bytes)

        if len(raw) != self.SIZE_HEADER + payload_len + self.SIZE_SIGNATURE:
            raise ValueError("Неверная длина пакета")

        # body = raw[: -self.SIZE_SIGNATURE]
        # signature = raw[-self.SIZE_SIGNATURE :]
        # if not ...              !!!!!!!!!!!!!!
        #     raise ValueError("Неверная подпись HMAC")

        header = PacketHeader(
            version=version,
            type=msg_type,
            flags=flags,
            device_id=device_id_bytes.hex(),
            session_key=session_key,
            msg_number=msg_number,
            payload_len=payload_len,
        )

        # разбор полезной нагрузки
        payload_bytes = raw[self.SIZE_HEADER : self.SIZE_HEADER + payload_len]

        if msg_type == 0x01:
            payload = self._parse_data(payload_bytes)
        elif msg_type == 0x10:
            payload = self._parse_action_req(payload_bytes)
        elif msg_type == 0x12:
            payload = self._parse_cmd_result(payload_bytes)
        else:
            raise ValueError(f"Неизвестный тип сообщения: {msg_type}")

        return ParsedPacket(header=header, payload=payload)

    def _parse_data(self, payload: bytes) -> DataPayload:
        if len(payload) < self.SIZE_DATA_HEADER:
            raise ValueError("Payload данных слишком короткий")

        stream_id, gap_from, first_id, count = struct.unpack(
            self.FMT_DATA_HEADER, payload[: self.SIZE_DATA_HEADER]
        )

        records_bytes = payload[self.SIZE_DATA_HEADER :]
        records = []
        offset = 0

        for _ in range(count):
            if offset >= len(records_bytes):
                break

            r_type = records_bytes[offset]
            offset += 1  # 1 байт сам тип

            if r_type == 0x01:
                if offset + self.SIZE_REC_HEALTH > len(records_bytes):
                    raise ValueError("Запись обрезана")
                rtc, batt, solar = struct.unpack(
                    self.FMT_REC_HEALTH,
                    records_bytes[offset : offset + self.SIZE_REC_HEALTH],
                )
                offset += self.SIZE_REC_HEALTH
                records.append(HealthRecord(rtc=rtc, battery_mv=batt, solar_mv=solar))

            elif r_type == 0x02:
                if offset + self.SIZE_REC_MAIN > len(records_bytes):
                    raise ValueError("Запись обрезана")
                vals = struct.unpack(
                    self.FMT_REC_MAIN,
                    records_bytes[offset : offset + self.SIZE_REC_MAIN],
                )
                offset += self.SIZE_REC_MAIN
                records.append(
                    MainDataRecord(
                        rtc=vals[0],
                        lat=vals[1],
                        lon=vals[2],
                        acc=list(vals[3:6]),
                        gyro=list(vals[6:9]),
                        mag=list(vals[9:12]),
                        temp=vals[12],
                        battery_mv=vals[13],
                        solar_mv=vals[14],
                    )
                )

            elif r_type == 0x03:
                if offset + self.SIZE_REC_TIME > len(records_bytes):
                    raise ValueError("Запись обрезана")
                rtc, off, src = struct.unpack(
                    self.FMT_REC_TIME,
                    records_bytes[offset : offset + self.SIZE_REC_TIME],
                )
                offset += self.SIZE_REC_TIME
                records.append(TimeSyncRecord(rtc=rtc, offset=off, source=src))

            else:
                logger.warning(f"Неизвестный тип записи: {r_type}")
                break

        return DataPayload(
            stream_id=stream_id, gap_from=gap_from, first_id=first_id, records=records
        )

    def _parse_action_req(self, payload: bytes) -> ActionRequestPayload:
        """(0x10) - разбор запроса действия"""
        if len(payload) < self.SIZE_ACTION_REQ:
            raise ValueError("Payload запроса действия слишком короткий")
        fw, cfg_ver, cfg_flags, rej_ver, safe_mode = struct.unpack(
            self.FMT_ACTION_REQ, payload[: self.SIZE_ACTION_REQ]
        )
        return ActionRequestPayload(
            fw_version=fw,
            config_version=cfg_ver,
            config_flags=cfg_flags,
            rejected_version=rej_ver,
            safe_mode=safe_mode,
        )

    def _parse_cmd_result(self, payload: bytes) -> CommandResultPayload:
        """(0x12) разбор результата команды"""
        if len(payload) < self.SIZE_CMD_RESULT:
            raise ValueError("Payload результата слишком короткий")
        cmd_id, result, error = struct.unpack(
            self.FMT_CMD_RESULT, payload[: self.SIZE_CMD_RESULT]
        )
        return CommandResultPayload(cmd_id=cmd_id, result=result, error=error)
