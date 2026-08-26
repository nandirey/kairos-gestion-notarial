from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, distinct
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from app.models.finance import CatalogoArancel
from app.api.v1.schemas.aranceles import ArancelCreate, ArancelUpdate

class ArancelesService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def listar(
        self,
        activo: Optional[bool] = None,
        tipo_calculo: Optional[str] = None
    ) -> List[CatalogoArancel]:
        """Lista todos los aranceles con filtros opcionales"""
        query = select(CatalogoArancel)
        
        if activo is not None:
            query = query.where(CatalogoArancel.activo == activo)
        if tipo_calculo:
            query = query.where(CatalogoArancel.tipo_calculo == tipo_calculo)
        
        query = query.order_by(CatalogoArancel.tipo_tramite)
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def obtener(self, arancel_id: UUID) -> Optional[CatalogoArancel]:
        """Obtiene un arancel por ID"""
        result = await self.db.execute(
            select(CatalogoArancel).where(CatalogoArancel.id_arancel == arancel_id)
        )
        return result.scalar_one_or_none()
    
    async def obtener_por_tipo(self, tipo_tramite: str) -> Optional[CatalogoArancel]:
        """Obtiene un arancel por tipo de trámite"""
        result = await self.db.execute(
            select(CatalogoArancel).where(
                and_(
                    CatalogoArancel.tipo_tramite == tipo_tramite,
                    CatalogoArancel.activo == True
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def obtener_tipos_tramite_activos(self) -> List[str]:
        """
        Obtiene los tipos de trámite únicos de los aranceles activos.
        Usa SELECT DISTINCT para mayor eficiencia.
        """
        query = select(
            distinct(CatalogoArancel.tipo_tramite)
        ).where(
            CatalogoArancel.activo == True
        ).order_by(
            CatalogoArancel.tipo_tramite
        )
        
        result = await self.db.execute(query)
        return [row[0] for row in result.all()]
    
    async def crear(
        self,
        data: ArancelCreate,
        usuario_id: UUID
    ) -> CatalogoArancel:
        """Crea un nuevo arancel"""
        arancel = CatalogoArancel(
            **data.model_dump(),
            id_usuario_creador=usuario_id,
            historial_cambios=[{
                "fecha": datetime.utcnow().isoformat(),
                "accion": "creacion",
                "usuario_id": str(usuario_id),
                "datos": data.model_dump()
            }]
        )
        
        self.db.add(arancel)
        await self.db.commit()
        await self.db.refresh(arancel)
        return arancel
    
    async def actualizar(
        self,
        arancel_id: UUID,
        data: ArancelUpdate,
        usuario_id: UUID
    ) -> Optional[CatalogoArancel]:
        """Actualiza un arancel existente"""
        arancel = await self.obtener(arancel_id)
        if not arancel:
            return None
        
        # Registrar historial
        cambios = data.model_dump(exclude_unset=True)
        if cambios:
            # We must create a new list for JSONB assignment to be detected by SQLAlchemy, or use flag_modified
            historial = list(arancel.historial_cambios) if arancel.historial_cambios else []
            historial.append({
                "fecha": datetime.utcnow().isoformat(),
                "accion": "actualizacion",
                "usuario_id": str(usuario_id),
                "cambios": cambios
            })
            arancel.historial_cambios = historial
            arancel.version += 1
        
        # Actualizar campos
        for key, value in cambios.items():
            setattr(arancel, key, value)
        
        arancel.id_usuario_actualizador = usuario_id
        arancel.fecha_actualizacion = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(arancel)
        return arancel
    
    async def desactivar(
        self,
        arancel_id: UUID,
        usuario_id: UUID
    ) -> bool:
        """Desactiva un arancel (soft delete)"""
        arancel = await self.obtener(arancel_id)
        if not arancel:
            return False
        
        arancel.activo = False
        arancel.id_usuario_actualizador = usuario_id
        arancel.fecha_actualizacion = datetime.utcnow()
        
        historial = list(arancel.historial_cambios) if arancel.historial_cambios else []
        historial.append({
            "fecha": datetime.utcnow().isoformat(),
            "accion": "desactivacion",
            "usuario_id": str(usuario_id)
        })
        arancel.historial_cambios = historial
        
        await self.db.commit()
        return True
