from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

# La URL real debería venir de config / variables de entorno
# Ej: postgresql+asyncpg://user:password@localhost/kairos_db
DATABASE_URL = "postgresql+asyncpg://user:password@localhost:6543/kairos_db"

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
)

async_session_maker = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependencia de FastAPI para inyectar la sesión asíncrona de base de datos.
    """
    async with async_session_maker() as session:
        yield session
