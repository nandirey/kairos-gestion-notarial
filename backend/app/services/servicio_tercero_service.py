from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from uuid import UUID
from datetime import datetime
from typing import List, Dict, Any, Optional

from app.models.servicio_tercero import ServicioTercero, EstadoServicio
from app.api.v1.schemas.servicio_tercero import ServicioTerceroCreate, ServicioTerceroUpdate
from app.services.notificacion_service import NotificacionService

class ServicioTerceroService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.notificacion_service = NotificacionService()

    async def listar(self, skip: int = 0, limit: int = 100, cliente_id: Optional[UUID] = None) -> Dict[str, Any]:
        query = select(ServicioTercero)
        
        if cliente_id:
            query = query.where(ServicioTercero.id_cliente == cliente_id)
            
        total_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(total_query)
        total = total_result.scalar() or 0
        
        query = query.order_by(ServicioTercero.fecha_solicitud.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        items = result.scalars().all()
        
        return {
            "items": items,
            "total": total,
            "page": skip // limit + 1 if limit > 0 else 1,
            "size": limit
        }

    async def crear(self, servicio_in: ServicioTerceroCreate, current_user_id: UUID) -> ServicioTercero:
        db_servicio = ServicioTercero(
            **servicio_in.model_dump(),
            id_usuario_creador=current_user_id
        )
        
        self.db.add(db_servicio)
        await self.db.commit()
        await self.db.refresh(db_servicio)
        
        if db_servicio.id_responsable:
            await self.notificacion_service.enviar_notificacion(
                usuario_id=db_servicio.id_responsable,
                titulo="Nuevo Servicio a Terceros Asignado",
                mensaje=f"Se te ha asignado el servicio: {db_servicio.nombre}",
                tipo="asignacion_servicio",
                referencia_id=db_servicio.id_servicio
            )
            
        return db_servicio

    async def obtener_por_id(self, servicio_id: UUID) -> Optional[ServicioTercero]:
        result = await self.db.execute(
            select(ServicioTercero).where(ServicioTercero.id_servicio == servicio_id)
        )
        return result.scalar_one_or_none()

    async def actualizar_estado(
        self, 
        servicio_id: UUID, 
        nuevo_estado: EstadoServicio, 
        current_user_id: UUID
    ) -> ServicioTercero:
        db_servicio = await self.obtener_por_id(servicio_id)
        if not db_servicio:
            raise ValueError(f"Servicio con id {servicio_id} no encontrado")
            
        if nuevo_estado == EstadoServicio.EN_PROCESO and db_servicio.estado == EstadoServicio.SOLICITADO:
            db_servicio.fecha_inicio = datetime.utcnow()
            
        elif nuevo_estado == EstadoServicio.COMPLETADO:
            db_servicio.fecha_completado = datetime.utcnow()
            
        db_servicio.estado = nuevo_estado
        await self.db.commit()
        await self.db.refresh(db_servicio)
        
        print(f"Estado de servicio {servicio_id} actualizado a {nuevo_estado}")
        return db_servicio

    async def actualizar(
        self,
        servicio_id: UUID,
        servicio_in: ServicioTerceroUpdate
    ) -> ServicioTercero:
        db_servicio = await self.obtener_por_id(servicio_id)
        if not db_servicio:
            raise ValueError(f"Servicio con id {servicio_id} no encontrado")
        
        update_data = servicio_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_servicio, field, value)
            
        await self.db.commit()
        await self.db.refresh(db_servicio)
        return db_servicio

    async def obtener_metricas(self) -> Dict[str, Any]:
        total_result = await self.db.execute(select(func.count(ServicioTercero.id_servicio)))
        total = total_result.scalar() or 0
        
        estados_result = await self.db.execute(
            select(ServicioTercero.estado, func.count(ServicioTercero.id_servicio)).group_by(ServicioTercero.estado)
        )
        estados = estados_result.all()
        
        tipos_result = await self.db.execute(
            select(ServicioTercero.tipo, func.count(ServicioTercero.id_servicio)).group_by(ServicioTercero.tipo)
        )
        tipos = tipos_result.all()
        
        hoy = datetime.utcnow()
        vencidos_result = await self.db.execute(
            select(func.count(ServicioTercero.id_servicio)).where(
                ServicioTercero.fecha_compromiso < hoy,
                ServicioTercero.estado.notin_([EstadoServicio.COMPLETADO, EstadoServicio.ENTREGADO])
            )
        )
        vencidos = vencidos_result.scalar() or 0
        
        ingresos_pendientes_result = await self.db.execute(
            select(func.sum(ServicioTercero.presupuesto_ui)).where(
                ServicioTercero.facturado == False,
                ServicioTercero.estado != EstadoServicio.CANCELADO
            )
        )
        ingresos_pendientes = ingresos_pendientes_result.scalar() or 0.0
        
        ingresos_facturados_result = await self.db.execute(
            select(func.sum(ServicioTercero.presupuesto_ui)).where(
                ServicioTercero.facturado == True
            )
        )
        ingresos_facturados = ingresos_facturados_result.scalar() or 0.0
        
        return {
            "total_servicios": total,
            "por_estado": {e[0]: e[1] for e in estados},
            "por_tipo": {t[0]: t[1] for t in tipos},
            "servicios_vencidos": vencidos,
            "ingresos_pendientes_ui": ingresos_pendientes,
            "ingresos_facturados_ui": ingresos_facturados
        }
