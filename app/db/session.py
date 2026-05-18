"""Async SQLAlchemy session factory."""

from collections.abc import AsyncGenerator

from fastapi import Request
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings


class DatabaseManager:
    def __init__(self, settings: Settings) -> None:
        self._engine = create_async_engine(
            str(settings.database_url),
            echo=settings.debug,
            pool_pre_ping=True,
        )
        self.session_factory = async_sessionmaker(
            self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    async def connect(self) -> None:
        async with self._engine.begin() as conn:
            await conn.run_sync(lambda _: None)

    async def disconnect(self) -> None:
        await self._engine.dispose()


async def get_db_session(request: Request) -> AsyncGenerator[AsyncSession]:
    async with request.app.state.db.session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
