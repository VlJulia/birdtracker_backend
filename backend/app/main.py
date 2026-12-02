from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.init_data import init_birds
from app.routers import (
    birds,
    command_priority,
    command_status,
    commands,
    sensor_data,
    sensor_versions,
    sensors,
)

app = FastAPI(title="Bird Tracking Service")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Создание таблиц при первом запуске
Base.metadata.create_all(bind=engine)


# Инициализация таблицы птиц
@app.on_event("startup")
def on_startup():
    init_birds()


# Регистрация роутеров
app.include_router(sensor_versions.router)
app.include_router(sensors.router)
app.include_router(birds.router)
app.include_router(sensor_data.router)
app.include_router(command_priority.router)
app.include_router(commands.router)
app.include_router(command_status.router)
