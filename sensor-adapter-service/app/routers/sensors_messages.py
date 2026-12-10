from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.models import SensorMessage
from app.core.schemas import (
    SensorMessageCreate,
    SensorMessageResponse,
)

router = APIRouter(prefix="/sensors_messages", tags=["Sensors data"])


@router.post(
    "/", response_model=SensorMessageResponse, status_code=status.HTTP_201_CREATED
)
async def create_sensor_message(
    payload: SensorMessageCreate, db: AsyncSession = Depends(get_db)
):
    new_record = SensorMessage(
        device_id=payload.device_id,
        timestamp=payload.timestamp,
        latitude=payload.latitude,
        longitude=payload.longitude,
        data=payload.data,
    )

    db.add(new_record)
    await db.commit()
    await db.refresh(new_record)
    return new_record


@router.get("/", response_model=list[SensorMessageResponse])
async def get_sensor_messages(
    id: int | None = Query(None, description="ID сообщения"),
    device_id: str | None = Query(None, description="ID устройства (hex)"),
    timestamp: int | None = Query(None, description="Время в RTC (секунды)"),
    db: AsyncSession = Depends(get_db),
):

    stmt = select(SensorMessage)

    if id is not None:
        stmt = stmt.where(SensorMessage.id == id)
    if device_id is not None:
        stmt = stmt.where(SensorMessage.device_id == device_id)
    if timestamp is not None:
        stmt = stmt.where(SensorMessage.timestamp == timestamp)

    result = await db.execute(stmt)

    messages = result.scalars().all()

    return messages


@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_sensor_message(message_id: int, db: AsyncSession = Depends(get_db)):

    stmt = select(SensorMessage).where(SensorMessage.id == message_id)
    result = await db.execute(stmt)
    message = result.scalar_one_or_none()

    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Сообщение не найдено"
        )

    await db.delete(message)
    await db.commit()
