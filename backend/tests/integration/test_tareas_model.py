import pytest
from datetime import datetime
from uuid import uuid4
from sqlalchemy import select
from app.models.operation import Tarea, Workflow, Estado
from app.models.core import Expediente

@pytest.fixture
async def local_setup_workflow(db_session):
    wf = Workflow(nombre="WORKFLOW_TAREAS", version="1.0")
    db_session.add(wf)
    await db_session.flush()
    
    estado = Estado(id_workflow=wf.id_workflow, nombre="ESTADO_TAREAS")
    db_session.add(estado)
    await db_session.commit()
    return wf, estado

@pytest.fixture
async def setup_expediente(db_session, local_setup_workflow):
    wf, estado = local_setup_workflow
    exp = Expediente(
        codigo_exp=f"EXP-TAREAS-{uuid4().hex[:6]}",
        id_workflow=wf.id_workflow,
        id_estado_actual=estado.id_estado
    )
    db_session.add(exp)
    await db_session.commit()
    return exp

@pytest.mark.asyncio
async def test_crear_tarea_con_metadata(db_session, setup_expediente, local_setup_workflow):
    expediente = setup_expediente
    _, estado = local_setup_workflow
    
    # Crear tarea con metadata
    tarea = Tarea(
        id_expediente=expediente.id_expediente,
        id_estado=estado.id_estado,
        titulo="Verificar documento",
        descripcion="Revisar la escritura pública",
        tipo_tarea="revision",
        prioridad="Alta",
        metadata_tarea={
            "documento_id": str(uuid4()),
            "tipo_documento": "escritura_publica"
        }
    )
    db_session.add(tarea)
    await db_session.commit()
    
    # Verificar
    stmt = select(Tarea).filter_by(id_tarea=tarea.id_tarea)
    res = await db_session.execute(stmt)
    db_tarea = res.scalars().first()
    
    assert db_tarea is not None
    assert db_tarea.id_tarea is not None
    assert db_tarea.fecha_creacion is not None
    assert db_tarea.metadata_tarea["tipo_documento"] == "escritura_publica"

@pytest.mark.asyncio
async def test_completar_tarea_actualiza_fecha(db_session, setup_expediente, local_setup_workflow):
    expediente = setup_expediente
    _, estado = local_setup_workflow
    
    # Crear tarea
    tarea = Tarea(
        id_expediente=expediente.id_expediente,
        id_estado=estado.id_estado,
        titulo="Tarea para completar",
        descripcion="Desc",
    )
    db_session.add(tarea)
    await db_session.commit()
    
    # Completar tarea
    tarea.estado_tarea = "Completada"
    tarea.fecha_completada = datetime.utcnow()
    db_session.add(tarea)
    await db_session.commit()
    
    # Verificar
    stmt = select(Tarea).filter_by(id_tarea=tarea.id_tarea)
    res = await db_session.execute(stmt)
    db_tarea = res.scalars().first()
    
    assert db_tarea.fecha_completada is not None
    assert (datetime.utcnow() - db_tarea.fecha_completada).total_seconds() < 5
