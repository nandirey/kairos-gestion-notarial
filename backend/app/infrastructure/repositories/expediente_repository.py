from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select

from app.infrastructure.repositories.base import BaseRepository
from app.models.core import Expediente, ParteExpediente
from app.models.governance import Auditoria
from app.models.operation import Evento
from uuid import UUID

class ExpedienteRepository(BaseRepository[Expediente]):
    def __init__(self, session: AsyncSession):
        super().__init__(Expediente, session)

    async def get_with_partes(self, id: UUID) -> Optional[Expediente]:
        stmt = select(Expediente).options(selectinload(Expediente.partes)).filter_by(id_expediente=id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_all_with_partes(self, skip: int = 0, limit: int = 100):
        stmt = select(Expediente).options(selectinload(Expediente.partes)).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_evento(self, evento: Evento) -> Evento:
        self.session.add(evento)
        await self.session.flush()
        return evento

    async def create_auditoria(self, auditoria: Auditoria) -> Auditoria:
        self.session.add(auditoria)
        await self.session.flush()
        return auditoria
