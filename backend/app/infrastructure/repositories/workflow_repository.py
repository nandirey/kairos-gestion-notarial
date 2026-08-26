from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.repositories.base import BaseRepository
from app.models.operation import Workflow, Estado
from uuid import UUID

class WorkflowRepository(BaseRepository[Workflow]):
    def __init__(self, session: AsyncSession):
        super().__init__(Workflow, session)

    async def get_by_nombre(self, nombre: str) -> Optional[Workflow]:
        stmt = select(Workflow).filter_by(nombre=nombre)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_estado_inicial(self, id_workflow: UUID) -> Optional[Estado]:
        # Para el MVP, asumiremos que el estado "Iniciado" o el primer estado insertado
        # es el estado inicial, o buscamos por un flag si lo hubiera.
        # Aquí vamos a buscar un estado que se llame "Iniciado" para ese workflow.
        stmt = select(Estado).filter_by(id_workflow=id_workflow, nombre="Iniciado")
        result = await self.session.execute(stmt)
        estado = result.scalars().first()
        
        # Si no hay "Iniciado", devolver cualquiera asociado al workflow (fallback simple para MVP)
        if not estado:
            stmt = select(Estado).filter_by(id_workflow=id_workflow)
            result = await self.session.execute(stmt)
            estado = result.scalars().first()
            
        return estado
