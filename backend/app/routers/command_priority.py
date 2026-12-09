from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CommandPriority
from app.schemas import CommandPriorityCreate, CommandPriorityResponse

router = APIRouter(prefix="/command-priority", tags=["Command Priority"])


@router.post(
    "/", response_model=CommandPriorityResponse, status_code=status.HTTP_201_CREATED
)
def create_command_priority(
    payload: CommandPriorityCreate, db: Session = Depends(get_db)
):
    # никаких дубликатов
    existing = (
        db.query(CommandPriority)
        .filter(
            CommandPriority.firmware_id == payload.firmware_id,
            CommandPriority.command_id == payload.command_id,
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Приоритет для этой команды и прошивки уже задан",
        )

    # Создаем новую запись
    new_priority = CommandPriority(
        firmware_id=payload.firmware_id,
        command_id=payload.command_id,
        priority=payload.priority,
    )

    db.add(new_priority)
    db.commit()
    db.refresh(new_priority)

    return new_priority


@router.get("/", response_model=list[CommandPriorityResponse])
def get_all_priorities(limit: int = 10, offset: int = 0, db: Session = Depends(get_db)):
    priorities = db.query(CommandPriority).offset(offset).limit(limit).all()
    return priorities


@router.get("/{firmware_id}/{command_id}", response_model=CommandPriorityResponse)
def get_priority(firmware_id: int, command_id: int, db: Session = Depends(get_db)):

    priority = (
        db.query(CommandPriority)
        .filter(
            CommandPriority.firmware_id == firmware_id,
            CommandPriority.command_id == command_id,
        )
        .first()
    )

    if not priority:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Приоритет не найден"
        )

    return priority


@router.put("/{firmware_id}/{command_id}", response_model=CommandPriorityResponse)
def update_priority(
    firmware_id: int,
    command_id: int,
    new_priority_value: int,
    db: Session = Depends(get_db),
):
    priority = (
        db.query(CommandPriority)
        .filter(
            CommandPriority.firmware_id == firmware_id,
            CommandPriority.command_id == command_id,
        )
        .first()
    )

    if not priority:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Приоритет не найден"
        )

    priority.priority = new_priority_value
    db.commit()
    db.refresh(priority)

    return priority


@router.delete("/{firmware_id}/{command_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_priority(firmware_id: int, command_id: int, db: Session = Depends(get_db)):
    priority = (
        db.query(CommandPriority)
        .filter(
            CommandPriority.firmware_id == firmware_id,
            CommandPriority.command_id == command_id,
        )
        .first()
    )

    if not priority:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Приоритет не найден"
        )

    db.delete(priority)
    db.commit()
