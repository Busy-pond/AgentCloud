from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

try:
    from config import settings
except ImportError:
    from apps.backend.config import settings


def _create_engine_and_sessionmaker():
    url = settings.DATABASE_URL
    if url.startswith("sqlite://") and not url.startswith("sqlite+"):
        url = url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    eng = create_async_engine(
        url,
        echo=False,
        future=True,
        pool_pre_ping=True,
        pool_recycle=300,
    )
    session_factory = async_sessionmaker(
        bind=eng,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    return eng, session_factory


try:
    engine, AsyncSessionLocal = _create_engine_and_sessionmaker()
except Exception:
    engine = None
    AsyncSessionLocal = None


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    global engine, AsyncSessionLocal
    if AsyncSessionLocal is None:
        engine, AsyncSessionLocal = _create_engine_and_sessionmaker()

    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()