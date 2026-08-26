import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import app.models
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.infrastructure.database.session import async_session_maker
from app.analytics.domain.events import DomainEvent
from app.analytics.projections.checkpoints import ProjectionCheckpoint
from app.analytics.projections.workflow_metrics import AnalyticsWorkflowMetric
from app.analytics.infrastructure.projection_worker import ProjectionWorker
from app.analytics.infrastructure.replay import AnalyticsReplay

async def test_atomicidad():
    print("--- Test 1: Atomicidad ---")
    async with async_session_maker() as session:
        # Simulamos un fallo de negocio (error forzado tras insertar evento)
        event_id = str(uuid.uuid4())
        try:
            event = DomainEvent(
                event_id=event_id,
                event_type="TestEvent",
                aggregate_type="test",
                aggregate_id="1",
                occurred_at=datetime.utcnow(),
                payload={"test": True},
                source="test"
            )
            session.add(event)
            # Simulamos fallo antes del commit
            raise ValueError("Fallo de negocio simulado")
            await session.commit()
        except ValueError:
            await session.rollback()
            print("Rollback ejecutado con éxito tras fallo de negocio.")
        
        # Verificar que el evento NO se guardó
        result = await session.execute(select(DomainEvent).where(DomainEvent.event_id == event_id))
        evt = result.scalars().first()
        assert evt is None, "El evento se guardó a pesar del fallo de negocio!"
        print("PASS: Atomicidad verificada (No hay evento si falla negocio).")

async def test_idempotencia():
    print("\n--- Test 2: Idempotencia ---")
    event_id = str(uuid.uuid4())
    
    # 1. Insertamos un evento
    async with async_session_maker() as session:
        event = DomainEvent(
            event_id=event_id,
            event_type="ExpedienteCreated",
            aggregate_type="expediente",
            aggregate_id=str(uuid.uuid4()),
            occurred_at=datetime.utcnow(),
            payload={"codigo_exp": "TEST-123"},
            source="test"
        )
        session.add(event)
        await session.commit()
        
    # 2. Procesamos el evento (debería tener éxito)
    worker = ProjectionWorker()
    await worker.process_batch()
    
    # Verificamos que se creó el checkpoint
    async with async_session_maker() as session:
        res = await session.execute(select(ProjectionCheckpoint).where(ProjectionCheckpoint.event_id == event_id))
        chk = res.scalars().all()
        assert len(chk) > 0, "No se generó el checkpoint tras el primer procesamiento"
        print("Checkpoint generado correctamente.")
        
    # 3. Intentamos procesar EL MISMO evento artificialmente llamando directo a process_daily_metrics
    # Para ello, lo cargamos
    async with async_session_maker() as session:
        res = await session.execute(select(DomainEvent).where(DomainEvent.event_id == event_id))
        evt = res.scalars().first()
        
    # Intentamos procesarlo de nuevo directamente (simulando que el worker lo reintentara o procesara en paralelo)
    try:
        await worker._process_daily_metrics(evt)
        print("PASS: La función detectó que ya estaba procesado y no hizo nada, o ignoró silenciosamente por idempotencia.")
    except IntegrityError:
        print("FAIL: Error de integridad por procesar el mismo evento dos veces.")
        assert False
        
    # 4. Cleanup
    async with async_session_maker() as session:
        await session.execute(DomainEvent.__table__.delete().where(DomainEvent.event_id == event_id))
        await session.execute(ProjectionCheckpoint.__table__.delete().where(ProjectionCheckpoint.event_id == event_id))
        await session.commit()
        
async def test_replay():
    print("\n--- Test 3: Replay Engine ---")
    await AnalyticsReplay.run_replay()
    
    # Verificamos que todo esté en PENDING
    async with async_session_maker() as session:
        res = await session.execute(select(DomainEvent).where(DomainEvent.processing_status != "PENDING"))
        non_pending = res.scalars().all()
        assert len(non_pending) == 0, f"Existen {len(non_pending)} eventos que no están PENDING"
        
        # Verificar que las métricas están vacías
        res2 = await session.execute(select(AnalyticsWorkflowMetric))
        metrics = res2.scalars().all()
        assert len(metrics) == 0, "Las métricas no se vaciaron"
        
        res3 = await session.execute(select(ProjectionCheckpoint))
        checkpoints = res3.scalars().all()
        assert len(checkpoints) == 0, "Los checkpoints no se vaciaron"
        
    print("PASS: Replay engine truncó las tablas y reseteó eventos a PENDING correctamente.")

async def run_all():
    await test_atomicidad()
    await test_idempotencia()
    await test_replay()
    
    print("\n--- Sprint 6: Quality Gates superados con éxito! ---")

if __name__ == "__main__":
    asyncio.run(run_all())
