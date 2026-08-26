from uuid import UUID
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import joinedload
from fastapi import HTTPException, status
from datetime import datetime

from app.models.operation import Tarea
from app.api.v1.schemas.tarea import TareaCreate, TareaUpdate, EstadoTarea

from app.models.core import Usuario, Expediente
from app.services.notificacion_service import NotificacionService

class TareaService:
    @staticmethod
    async def get_tarea(db: AsyncSession, id_tarea: UUID) -> Tarea:
        stmt = select(Tarea).filter(Tarea.id_tarea == id_tarea)
        result = await db.execute(stmt)
        tarea = result.scalar_one_or_none()
        if not tarea:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tarea {id_tarea} no encontrada"
            )
        return tarea

    @staticmethod
    async def get_tareas_by_expediente(
        db: AsyncSession, 
        id_expediente: UUID, 
        skip: int = 0, 
        limit: int = 100
    ) -> Tuple[List[Tarea], int]:
        # Contar total
        count_stmt = select(func.count(Tarea.id_tarea)).filter(Tarea.id_expediente == id_expediente)
        total = await db.scalar(count_stmt)

        # Obtener paginado
        stmt = select(Tarea).filter(Tarea.id_expediente == id_expediente).offset(skip).limit(limit)
        result = await db.execute(stmt)
        tareas = list(result.scalars().all())
        
        return tareas, total

    @staticmethod
    async def create_tarea(db: AsyncSession, id_expediente: UUID, tarea_in: TareaCreate, current_user: Usuario) -> Tarea:
        db_tarea = Tarea(
            id_expediente=id_expediente,
            id_estado=tarea_in.id_estado,
            titulo=tarea_in.titulo,
            descripcion=tarea_in.descripcion,
            id_responsable=tarea_in.id_responsable,
            id_creador=current_user.id_usuario,
            tipo_tarea=tarea_in.tipo_tarea,
            prioridad=tarea_in.prioridad.value,
            fecha_limite=tarea_in.fecha_limite,
            orden=tarea_in.orden,
            grupo=tarea_in.grupo,
            es_automatica=tarea_in.es_automatica,
            requiere_aprobacion=tarea_in.requiere_aprobacion,
            dependencias=tarea_in.dependencias,
            metadata_tarea=tarea_in.metadata_tarea
        )
        db.add(db_tarea)
        await db.commit()
        await db.refresh(db_tarea)
        
        # Emit DomainEvent TaskCreated
        from app.analytics.infrastructure.event_store import EventStore
        EventStore.record_event(
            db=db,
            event_type="TaskCreated",
            aggregate_type="tarea",
            aggregate_id=db_tarea.id_tarea,
            user_id=current_user.id_usuario,
            payload={
                "expediente_id": str(id_expediente),
                "estado_id": str(db_tarea.id_estado),
                "tipo_tarea": db_tarea.tipo_tarea
            }
        )

        # 🔥 Notificación: Nueva tarea
        if db_tarea.id_responsable:
            # Obtener expediente para el código
            stmt = select(Expediente).filter(Expediente.id_expediente == id_expediente)
            result = await db.execute(stmt)
            expediente = result.scalar_one_or_none()
            codigo_exp = expediente.codigo_exp if expediente else "Desconocido"

            notificacion_service = NotificacionService(db)
            
            # Notificar al responsable
            await notificacion_service.crear_notificacion(
                usuario_id=db_tarea.id_responsable,
                titulo="📝 Nueva Tarea Asignada",
                mensaje=f"Tarea '{db_tarea.titulo}' asignada en el expediente {codigo_exp}.",
                tipo="INFO",
                referencia_id=db_tarea.id_tarea,
                referencia_tipo="tarea",
                accion_url=f"/expedientes/{id_expediente}"
            )

        return db_tarea

    @staticmethod
    async def update_tarea(db: AsyncSession, id_tarea: UUID, tarea_in: TareaUpdate, current_user: Usuario) -> Tarea:
        db_tarea = await TareaService.get_tarea(db, id_tarea)
        
        update_data = tarea_in.model_dump(exclude_unset=True)
        
        # Lógica especial para cambio de estado
        if "estado_tarea" in update_data:
            nuevo_estado = update_data["estado_tarea"]
            if nuevo_estado == EstadoTarea.EN_PROGRESO and db_tarea.estado_tarea == EstadoTarea.PENDIENTE.value:
                db_tarea.fecha_inicio = datetime.utcnow()
                from app.analytics.infrastructure.event_store import EventStore
                EventStore.record_event(
                    db=db,
                    event_type="TaskStarted",
                    aggregate_type="tarea",
                    aggregate_id=db_tarea.id_tarea,
                    user_id=current_user.id_usuario,
                    payload={
                        "expediente_id": str(db_tarea.id_expediente),
                        "estado_id": str(db_tarea.id_estado),
                    }
                )
            elif nuevo_estado == EstadoTarea.COMPLETADA and db_tarea.estado_tarea != EstadoTarea.COMPLETADA.value:
                db_tarea.fecha_completada = datetime.utcnow()
                
                active_time = 0
                if db_tarea.fecha_inicio:
                    active_time = (db_tarea.fecha_completada - db_tarea.fecha_inicio).total_seconds()
                    
                from app.analytics.infrastructure.event_store import EventStore
                EventStore.record_event(
                    db=db,
                    event_type="TaskCompleted",
                    aggregate_type="tarea",
                    aggregate_id=db_tarea.id_tarea,
                    user_id=current_user.id_usuario,
                    payload={
                        "expediente_id": str(db_tarea.id_expediente),
                        "estado_id": str(db_tarea.id_estado),
                        "active_time_seconds": active_time
                    }
                )
                
            update_data["estado_tarea"] = nuevo_estado.value
            
        if "prioridad" in update_data and update_data["prioridad"] is not None:
            update_data["prioridad"] = update_data["prioridad"].value

        for field, value in update_data.items():
            setattr(db_tarea, field, value)

        await db.commit()
        await db.refresh(db_tarea)

        # 🔥 Notificación: Tarea completada
        if "estado_tarea" in update_data and update_data["estado_tarea"] == EstadoTarea.COMPLETADA.value:
            notificacion_service = NotificacionService(db)
            
            # Obtener expediente
            stmt = select(Expediente).filter(Expediente.id_expediente == db_tarea.id_expediente)
            result = await db.execute(stmt)
            expediente = result.scalar_one_or_none()
            codigo_exp = expediente.codigo_exp if expediente else "Desconocido"
            
            # Notificar al creador de la tarea
            if db_tarea.id_creador and db_tarea.id_creador != current_user.id_usuario:
                await notificacion_service.crear_notificacion(
                    usuario_id=db_tarea.id_creador,
                    titulo="✅ Tarea Completada",
                    mensaje=f"La tarea '{db_tarea.titulo}' fue completada por {current_user.nombre}.",
                    tipo="SUCCESS",
                    referencia_id=db_tarea.id_tarea,
                    referencia_tipo="tarea",
                    accion_url=f"/expedientes/{db_tarea.id_expediente}"
                )
            
            # Notificar al responsable del expediente (si es diferente)
            if expediente and expediente.id_responsable and expediente.id_responsable not in [db_tarea.id_creador, current_user.id_usuario]:
                await notificacion_service.crear_notificacion(
                    usuario_id=expediente.id_responsable,
                    titulo="📝 Tarea Completada",
                    mensaje=f"La tarea '{db_tarea.titulo}' ha sido completada en el expediente {codigo_exp}.",
                    tipo="INFO",
                    referencia_id=db_tarea.id_tarea,
                    referencia_tipo="tarea",
                    accion_url=f"/expedientes/{db_tarea.id_expediente}"
                )
            
            # Notificar al usuario que completó (confirmación)
            id_responsable_exp = expediente.id_responsable if expediente else None
            if current_user.id_usuario not in [db_tarea.id_creador, id_responsable_exp]:
                await notificacion_service.crear_notificacion(
                    usuario_id=current_user.id_usuario,
                    titulo="✅ Tarea Completada",
                    mensaje=f"La tarea '{db_tarea.titulo}' fue completada exitosamente.",
                    tipo="SUCCESS",
                    referencia_id=db_tarea.id_tarea,
                    referencia_tipo="tarea"
                )

        return db_tarea

    @staticmethod
    async def listar_por_usuario(
        db: AsyncSession,
        usuario_id: UUID,
        estado: Optional[str] = None,
        prioridad: Optional[str] = None,
        vencidas: bool = False,
        limit: int = 50,
        offset: int = 0
    ) -> List[Tarea]:
        query = select(Tarea).where(Tarea.id_responsable == usuario_id)
        
        # Intentar cargar relaciones
        if hasattr(Tarea, 'expediente'):
            query = query.options(joinedload(Tarea.expediente))
        if hasattr(Tarea, 'responsable'):
            query = query.options(joinedload(Tarea.responsable))

        if estado:
            query = query.where(Tarea.estado_tarea == estado)
        
        if prioridad:
            query = query.where(Tarea.prioridad == prioridad)
        
        if vencidas:
            query = query.where(
                and_(
                    Tarea.fecha_limite < datetime.utcnow(),
                    Tarea.estado_tarea != EstadoTarea.COMPLETADA.value
                )
            )
        
        query = query.order_by(
            Tarea.prioridad.desc(),
            Tarea.fecha_limite.asc()
        ).offset(offset).limit(limit)
        
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def obtener_estadisticas_usuario(db: AsyncSession, usuario_id: UUID) -> Dict[str, Any]:
        query = select(Tarea).where(Tarea.id_responsable == usuario_id)
        result = await db.execute(query)
        tareas = list(result.scalars().all())
        
        total = len(tareas)
        pendientes = len([t for t in tareas if t.estado_tarea == EstadoTarea.PENDIENTE.value])
        en_progreso = len([t for t in tareas if t.estado_tarea == EstadoTarea.EN_PROGRESO.value])
        completadas = len([t for t in tareas if t.estado_tarea == EstadoTarea.COMPLETADA.value])
        vencidas = len([
            t for t in tareas 
            if t.fecha_limite and t.fecha_limite < datetime.utcnow() 
            and t.estado_tarea != EstadoTarea.COMPLETADA.value
        ])
        
        por_prioridad = {
            "Urgente": len([t for t in tareas if t.prioridad == "Urgente"]),
            "Alta": len([t for t in tareas if t.prioridad == "Alta"]),
            "Media": len([t for t in tareas if t.prioridad == "Media"]),
            "Baja": len([t for t in tareas if t.prioridad == "Baja"]),
        }
        
        return {
            "total": total,
            "pendientes": pendientes,
            "en_progreso": en_progreso,
            "completadas": completadas,
            "vencidas": vencidas,
            "por_prioridad": por_prioridad,
            "tasa_completado": round((completadas / total * 100) if total > 0 else 0, 1)
        }
