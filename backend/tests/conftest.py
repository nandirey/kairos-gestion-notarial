import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.models import Base

# Soporte para JSONB en SQLite para los tests
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import JSONB

@compiles(JSONB, 'sqlite')
def compile_jsonb_sqlite(type_, compiler, **kw):
    return 'JSON'


# Usar base de datos en memoria (SQLite) con motor asíncrono para tests rápidos
# Nota: SQLite no soporta JSONB nativo como PostgreSQL, 
# para tests reales de JSONB es mejor usar Testcontainers con Postgres.
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest_asyncio.fixture(scope="session")
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest_asyncio.fixture
async def db_session(engine) -> AsyncSession:
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    async with async_session() as session:
        yield session

from httpx import AsyncClient, ASGITransport
from app.main import app
from app.infrastructure.database.session import get_async_session
from app.models.operation import Workflow, Estado

@pytest.fixture
def override_get_db(db_session):
    async def _override_get_db():
        yield db_session
    app.dependency_overrides[get_async_session] = _override_get_db
    
    # Override get_current_active_user with a mock user
    from app.api.deps import get_current_active_user
    from app.models.core import Usuario
    import uuid
    from datetime import datetime, timezone
    
    async def _mock_get_current_user():
        return Usuario(
            id_usuario=uuid.uuid4(),
            nombre="Mock User",
            email="mock@example.com",
            hashed_password="mock",
            rol="ADMINISTRADOR",
            activo=True,
            fecha_creacion=datetime.now(timezone.utc)
        )
    
    app.dependency_overrides[get_current_active_user] = _mock_get_current_user
    
    yield
    app.dependency_overrides.clear()

@pytest.fixture
async def async_client(override_get_db):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client

@pytest.fixture
async def setup_workflow(db_session):
    from sqlalchemy import select
    stmt = select(Workflow).filter_by(nombre="COMPRAVENTA")
    res = await db_session.execute(stmt)
    wf = res.scalars().first()
    
    if not wf:
        wf = Workflow(nombre="COMPRAVENTA", version="1.0")
        db_session.add(wf)
        await db_session.flush()
        
        estado = Estado(id_workflow=wf.id_workflow, nombre="Iniciado")
        db_session.add(estado)
        await db_session.commit()
        
    return wf
