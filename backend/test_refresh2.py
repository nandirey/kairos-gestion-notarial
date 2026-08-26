import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select, text
from sqlalchemy.orm import declarative_base, relationship, mapped_column, Mapped
from sqlalchemy import String, ForeignKey
import uuid
from sqlalchemy.dialects.postgresql import UUID

Base = declarative_base()

class A(Base):
    __tablename__ = 'a'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bs = relationship("B", back_populates="a")

class B(Base):
    __tablename__ = 'b'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    a_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('a.id'))
    a = relationship("A", back_populates="bs")

async def test():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    async with async_session() as session:
        a = A()
        session.add(a)
        await session.flush()
        try:
            await session.refresh(a, ["bs"])
            print("Refresh worked!")
        except Exception as e:
            print("Refresh error:", repr(e))

asyncio.run(test())
