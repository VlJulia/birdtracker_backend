
from pydantic import BaseModel


class PacketHeader(BaseModel):
    version: int
    type: int
    flags: int
    device_id: str
    session_key: int
    msg_number: int
    payload_len: int

    @property
    def is_last(self) -> bool:
        return bool(self.flags & 0x01)

    @property
    def is_next(self) -> bool:
        return bool(self.flags & 0x02)


class BaseRecord(BaseModel):
    record_type: int
    rtc: int


class HealthRecord(BaseRecord):
    record_type: int = 0x01
    battery_mv: int
    solar_mv: int


class MainDataRecord(BaseRecord):
    record_type: int = 0x02
    lat: int
    lon: int
    acc: list[int]
    gyro: list[int]
    mag: list[int]
    temp: int
    battery_mv: int
    solar_mv: int


class TimeSyncRecord(BaseRecord):
    record_type: int = 0x03
    offset: int
    source: int


AnyRecord = HealthRecord | MainDataRecord | TimeSyncRecord


class DataPayload(BaseModel):
    stream_id: int
    gap_from: int
    first_id: int
    records: list[AnyRecord]


class ActionRequestPayload(BaseModel):
    fw_version: int
    config_version: int
    config_flags: int
    rejected_version: int
    safe_mode: int


class CommandResultPayload(BaseModel):
    cmd_id: int
    result: int
    error: int


class ParsedPacket(BaseModel):
    header: PacketHeader
    payload: DataPayload | ActionRequestPayload | CommandResultPayload
