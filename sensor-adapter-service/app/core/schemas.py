from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CoordinateResponse(BaseModel):
    latitude: float
    longitude: float
    timestamp: datetime
    light: float | None = None


class SensorMessageCreate(BaseModel):
    id: int
    device_id: int
    timestamp: datetime
    latitude: float | None
    longitude: float | None
    data: str


class SensorMessageResponse(BaseModel):
    id: int
    device_id: str
    timestamp: int
    latitude: float | None
    longitude: float | None
    data: dict

    model_config = ConfigDict(from_attributes=True)
