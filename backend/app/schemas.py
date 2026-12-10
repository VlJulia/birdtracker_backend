from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SensorVersionCreate(BaseModel):
    version: str


class SensorCreate(BaseModel):
    internal_id: str
    name: str
    version: str


class BirdCreate(BaseModel):
    bird_name: str


class SensorDataCreate(BaseModel):
    timestamp: datetime  # ISO 8601 standart YYYY-MM-DDTHH:MM:SSZ
    is_light: bool
    latitude: float
    longitude: float
    internal_id: str


class SensorDataBatchEntry(BaseModel):
    timestamp: datetime
    is_light: bool
    latitude: float
    longitude: float


class SensorDataBatchCreate(BaseModel):
    internal_id: str
    entries: list[SensorDataBatchEntry] = Field(min_length=1, max_length=128)


class CoordinateResponse(BaseModel):
    latitude: float
    longitude: float
    timestamp: datetime


class CommandCreate(BaseModel):
    name: str
    description: str | None = None
    params: str | None = None


class CommandResponse(BaseModel):
    id: int
    name: str
    description: str | None = None
    params: str | None = None

    model_config = ConfigDict(from_attributes=True)


class CommandUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    params: str | None = None


class CommandPriorityCreate(BaseModel):
    firmware_id: int
    command_id: int
    priority: int = 0


class CommandPriorityResponse(BaseModel):
    firmware_id: int
    command_id: int
    priority: int

    model_config = ConfigDict(from_attributes=True)


class CommandStatusCreate(BaseModel):
    sensor_id: int
    command_id: int
    firmware_id: int


# Для админки
class CommandStatusResponse(BaseModel):
    id: int
    sensor_id: int
    command_id: int
    firmware_id: int
    priority: int
    status: str
    created_at: datetime
    sent_at: datetime | None = None
    command_name: str | None = None
    command_params: str | None = None
    model_config = ConfigDict(from_attributes=True)


class CommandStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(pending|sent|done)$")
    priority: int | None
    session_key: int | None
    msg_number: int | None


class CommandExecutionResponse(BaseModel):
    id: int  # ID записи в очереди
    command_id: int
    command_name: str
    command_params: str | None = None
    priority: int
    firmware_id: int

    model_config = ConfigDict(from_attributes=True)


class CommandSentPayload(BaseModel):
    session_key: int
    msg_number: int
