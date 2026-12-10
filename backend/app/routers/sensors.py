from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Sensor, SensorVersion
from app.schemas import SensorCreate

router = APIRouter(prefix="/sensors", tags=["Sensors"])


@router.post("/create")
def create_sensor(sensor_data: SensorCreate, db: Session = Depends(get_db)):
    version = db.query(SensorVersion).filter_by(version=sensor_data.version).first()
    if not version:
        raise HTTPException(status_code=404, detail="Sensor version not found")

    sensor = Sensor(
        internal_id=sensor_data.internal_id, name=sensor_data.name, version=version
    )
    db.add(sensor)
    db.commit()
    return {"status": "Sensor added"}


@router.get("")
async def get_sensors(limit: int = 10, db: Session = Depends(get_db)):
    sensors = db.query(Sensor).limit(limit).all()
    return sensors


@router.get("/{sensor_id}")
async def get_sensor(sensor_id: int, db: Session = Depends(get_db)):
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    if not sensor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="датчик не найден"
        )
    return sensor


@router.post("{sensor_id}/set_version")
async def set_sensor_version(
    sensor_id: int, version: str, db: Session = Depends(get_db)
):
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    if not sensor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="датчик не найден"
        )
    version_db = db.query(SensorVersion).filter(SensorVersion.id == version).first()
    if not version_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Не найдена версия",
        )
    else:
        sensor.version = version
        db.commit()
        db.refresh(sensor)
    return sensor
