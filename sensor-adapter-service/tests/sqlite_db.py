import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.core.models import DeviceKey


def use_sqlite_device_keys(test: unittest.TestCase) -> AsyncEngine:
    """Подменяет базу ключей на файл SQLite во временной папке до конца теста."""
    tmp_dir = test.enterContext(tempfile.TemporaryDirectory())

    # NullPool: соединение не переживает event loop, а CLI запускает свой
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{Path(tmp_dir) / 'keys.db'}", poolclass=NullPool
    )
    sessions = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    test.enterContext(patch("app.core.device_keys.SessionLocal", sessions))
    return engine


async def create_device_keys_table(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(DeviceKey.__table__.create)
