from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Commands
from app.schemas import CommandCreate, CommandResponse, CommandUpdate

router = APIRouter(prefix="/commands", tags=["Commands"])


@router.post("/", response_model=CommandResponse, status_code=status.HTTP_201_CREATED)
def create_command(payload: CommandCreate, db: Session = Depends(get_db)):
    # никаких дубликатов
    existing = (
        db.query(Commands)
        .filter(Commands.name == payload.name, Commands.params == payload.params)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Комманда уже есть"
        )

    # Создаем новую запись
    new_command = Commands(
        name=payload.name, description=payload.description, params=payload.params
    )

    db.add(new_command)
    db.commit()
    db.refresh(new_command)

    return new_command


@router.get("/", response_model=list[CommandResponse])
def get_all_commands(limit: int = 10, offset: int = 0, db: Session = Depends(get_db)):
    commands = db.query(Commands).offset(offset).limit(limit).all()
    return commands


@router.get("/{command_id}", response_model=CommandResponse)
def get_command_by_id(command_id: int, db: Session = Depends(get_db)):
    command = (
        db.query(Commands)
        .filter(
            Commands.id == command_id,
        )
        .first()
    )

    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Команда не найдена"
        )

    return command


@router.get("/by-name/{command_name}", response_model=CommandResponse)
def get_command_by_name(command_name: str, db: Session = Depends(get_db)):
    command = (
        db.query(Commands)
        .filter(
            Commands.name == command_name,
        )
        .first()
    )

    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Команда не найдена"
        )

    return command


@router.put("/{command_id}", response_model=CommandUpdate)
def update_command(
    command_id: int, payload: CommandUpdate, db: Session = Depends(get_db)
):
    command = db.query(Commands).filter(Commands.id == command_id).first()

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


@router.delete("/{command_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_priority(command_id: int, db: Session = Depends(get_db)):
    command = db.query(Commands).filter(Commands.id == command_id).first()

    if not command:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Комманда не найдена"
        )

    db.delete(command)
    db.commit()
