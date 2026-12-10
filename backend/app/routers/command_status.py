from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import CommandPriority, CommandStatus
from app.schemas import (
    CommandSentPayload,
    CommandStatusCreate,
    CommandStatusResponse,
    CommandStatusUpdate,
)

router = APIRouter(prefix="/command-status", tags=["Commands Status"])


@router.post(
    "/", response_model=CommandStatusResponse, status_code=status.HTTP_201_CREATED
)
def create_command(payload: CommandStatusCreate, db: Session = Depends(get_db)):
    # никаких дубликатов
    existing = (
        db.query(CommandStatus)
        .filter(
            CommandStatus.sensor_id == payload.sensor_id,
            CommandStatus.command_id == payload.command_id,
            CommandStatus.firmware_id == payload.firmware_id,
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Комманда уже есть"
        )

    priority_record = (
        db.query(CommandPriority)
        .filter(
            CommandPriority.command_id == payload.command_id,
            CommandPriority.firmware_id == payload.firmware_id,
        )
        .first()
    )

    if not priority_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Приоритет для данной команды и прошивки не найден",
        )

    # Создаем новую запись
    new_command = CommandStatus(
        sensor_id=payload.sensor_id,
        command_id=payload.command_id,
        firmware_id=payload.firmware_id,
        priority=priority_record.priority,
        status="pending",
    )

    db.add(new_command)
    db.commit()
    db.refresh(new_command)

    return new_command


@router.get("/", response_model=list[CommandStatusResponse])
def get_command_statuses(
    sensor_id: int | None = Query(None, description="ID сенсора"),
    command_id: int | None = Query(None, description="ID команды"),
    firmware_id: int | None = Query(None, description="ID прошивки"),
    priority: int | None = Query(None, description="Приоритет"),
    status: str | None = Query(None, description="Статус"),
    sort_priority: bool | None = Query(True, description="Сортировка"),
    hide_done: bool | None = Query(True, description="Без уже сделанных"),
    send_first: bool | None = Query(True, description="Сортировка по отправленным"),
    db: Session = Depends(get_db),
):
    query = db.query(CommandStatus).options(joinedload(CommandStatus.command))

    if sensor_id is not None:
        query = query.filter(CommandStatus.sensor_id == sensor_id)
    if command_id is not None:
        query = query.filter(CommandStatus.command_id == command_id)
    if firmware_id is not None:
        query = query.filter(CommandStatus.firmware_id == firmware_id)
    if priority is not None:
        query = query.filter(CommandStatus.priority == priority)
    if status is not None:
        query = query.filter(CommandStatus.status == status)
    if hide_done:
        query = query.filter(CommandStatus.status != "done")

    order_criteria = []

    if send_first:
        order_criteria.append(desc(CommandStatus.status == "sent"))
    if sort_priority:
        order_criteria.append(CommandStatus.priority)

    if order_criteria:
        query = query.order_by(*order_criteria)

    return query.all()


@router.get("/actual/{sensor_id}", response_model=list[CommandStatusResponse])
def get_actual_command(
    sensor_id: int,
    firmware_id: int | None = Query(None, description="ID прошивки"),
    db: Session = Depends(get_db),
):
    query = db.query(CommandStatus).options(joinedload(CommandStatus.command))
    query = query.filter(CommandStatus.sensor_id == sensor_id)
    if firmware_id is not None:
        query = query.filter(CommandStatus.firmware_id == firmware_id)
    query = query.filter(CommandStatus.status != "done")

    order_criteria = [desc(CommandStatus.status == "sent"), CommandStatus.priority]
    query = query.order_by(*order_criteria)

    return query.all()


@router.put("/{command_id}", response_model=CommandStatusUpdate)
def put_command(
    command_id: int, payload: CommandStatusUpdate, db: Session = Depends(get_db)
):
    command = db.query(CommandStatus).filter(CommandStatus.id == command_id).first()

    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Команда не найдена"
        )

    update_data = payload.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(command, key, value)

    db.commit()
    db.refresh(command)

    return command


@router.post("/{command_id}/sent", response_model=CommandStatusUpdate)
def update_command_status_sent(
    command_id: int,
    payload: CommandSentPayload,
    db: Session = Depends(get_db),
):
    command = db.query(CommandStatus).filter(CommandStatus.id == command_id).first()
    if not command:
        raise HTTPException(status_code=404, detail="Команда не найдена")

    command.status = "sent"
    command.session_key = payload.session_key
    command.msg_number = payload.msg_number
    db.commit()
    db.refresh(command)
    return command


@router.post("/{command_id}/done", status_code=status.HTTP_204_NO_CONTENT)
def update_command_status_done(command_id: int, db: Session = Depends(get_db)):
    command = db.query(CommandStatus).filter(CommandStatus.id == command_id).first()
    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Команда не найдена"
        )
    db.delete(command)
    db.commit()


@router.delete("/{command_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_priority(command_id: int, db: Session = Depends(get_db)):
    command = db.query(CommandStatus).filter(CommandStatus.id == command_id).first()

    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Команда не найдена"
        )

    db.delete(command)
    db.commit()
