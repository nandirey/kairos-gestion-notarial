from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from app.models.system import AuditoriaLog

class AuditoriaService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def registrar(
        self,
        usuario_id: UUID,
        accion: str,
        modulo: str,
        detalles: Optional[Dict[str, Any]] = None,
        ip: Optional[str] = None
    ) -> AuditoriaLog:
        log = AuditoriaLog(
            id_usuario=usuario_id,
            accion=accion,
            modulo=modulo,
            detalles=detalles,
            ip=ip,
            fecha=datetime.utcnow()
        )
        self.db.add(log)
        await self.db.commit()
        await self.db.refresh(log)
        return log
    
    async def listar(
        self,
        modulo: Optional[str] = None,
        usuario_id: Optional[UUID] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[AuditoriaLog]:
        query = select(AuditoriaLog).order_by(desc(AuditoriaLog.fecha))
        
        if modulo:
            query = query.where(AuditoriaLog.modulo == modulo)
        if usuario_id:
            query = query.where(AuditoriaLog.id_usuario == usuario_id)
        
        query = query.offset(offset).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()
