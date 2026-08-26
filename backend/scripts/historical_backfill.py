import asyncio
import uuid
import sys
import os
from datetime import datetime, timezone
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.infrastructure.database.session import async_session_maker
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.core import Expediente
from app.models.operation import Tarea
from app.analytics.infrastructure.event_store import EventStore
from app.analytics.domain.events import DomainEvent

async def run_backfill():
    async with async_session_maker() as session:
        print("Iniciando backfill histórico de expedientes...")
        
        # 1. Expedientes
        result_exp = await session.execute(select(Expediente))
        expedientes = result_exp.scalars().all()
        
        exp_count = 0
        for exp in expedientes:
            occurred_at = exp.fecha_apertura or datetime.utcnow()
            if occurred_at.tzinfo is not None:
                occurred_at = occurred_at.replace(tzinfo=None)
                
            event = DomainEvent(
                event_id=str(uuid.uuid4()),
                event_type="ExpedienteCreated",
                event_version=1,
                aggregate_type="expediente",
                aggregate_id=str(exp.id_expediente),
                aggregate_version=1,
                user_id=str(exp.id_creador) if exp.id_creador else None,
                occurred_at=occurred_at,
                recorded_at=datetime.utcnow(),
                payload={
                    "codigo_exp": exp.codigo_exp
                },
                source="backfill",
                processing_status="PENDING",
                processing_attempts=0
            )
            session.add(event)
            exp_count += 1
            
        print(f"  > Generados {exp_count} eventos ExpedienteCreated")
        
        # 1.5 Expedientes Completados
        result_exp_comp = await session.execute(select(Expediente).where(Expediente.estado == "COMPLETADO"))
        expedientes_completados = result_exp_comp.scalars().all()
        
        exp_comp_count = 0
        for exp in expedientes_completados:
            occurred_at = exp.fecha_actualizacion or datetime.utcnow()
            if occurred_at.tzinfo is not None:
                occurred_at = occurred_at.replace(tzinfo=None)
            
            # calculate duration in seconds (mock value or real)
            duration = (occurred_at - (exp.fecha_apertura or occurred_at)).total_seconds()
                
            event = DomainEvent(
                event_id=str(uuid.uuid4()),
                event_type="ExpedienteCompleted",
                event_version=1,
                aggregate_type="expediente",
                aggregate_id=str(exp.id_expediente),
                aggregate_version=2,
                user_id=str(exp.id_creador) if exp.id_creador else None,
                occurred_at=occurred_at,
                recorded_at=datetime.utcnow(),
                payload={
                    "codigo_exp": exp.codigo_exp,
                    "workflow_type": "compraventa", # Mock default for analytics
                    "duration_seconds": duration,
                    "sla_met": duration < 86400 * 30 # Default SLA met if < 30 days
                },
                source="backfill",
                processing_status="PENDING",
                processing_attempts=0
            )
            session.add(event)
            exp_comp_count += 1
            
        print(f"  > Generados {exp_comp_count} eventos ExpedienteCompleted")

        # 2. Tareas completadas
        result_tareas = await session.execute(select(Tarea).where(Tarea.estado_tarea == 'COMPLETADA'))
        tareas = result_tareas.scalars().all()
        
        task_count = 0
        for tarea in tareas:
            # We don't necessarily have completed_at in this basic model, using updated_at or fallback
            occurred_at = tarea.fecha_completada or tarea.fecha_creacion or datetime.utcnow()
            if occurred_at.tzinfo is not None:
                occurred_at = occurred_at.replace(tzinfo=None)
            
            event = DomainEvent(
                event_id=str(uuid.uuid4()),
                event_type="TaskCompleted",
                event_version=1,
                aggregate_type="tarea",
                aggregate_id=str(tarea.id_tarea),
                aggregate_version=1,
                user_id=str(tarea.id_responsable) if hasattr(tarea, 'id_responsable') and tarea.id_responsable else None,
                occurred_at=occurred_at,
                recorded_at=datetime.utcnow(),
                payload={
                    "id_expediente": str(tarea.id_expediente),
                    "titulo": tarea.titulo
                },
                source="backfill",
                processing_status="PENDING",
                processing_attempts=0
            )
            session.add(event)
            task_count += 1
            
        print(f"  > Generados {task_count} eventos TaskCompleted")
        
        print("Guardando eventos en la base de datos...")
        await session.commit()
        print("Backfill finalizado con éxito.")

if __name__ == "__main__":
    asyncio.run(run_backfill())
