import pytest
from sqlalchemy import select
from app.models.core import Persona, Expediente, ParteExpediente
from app.models.operation import Workflow, Estado

@pytest.mark.asyncio
async def test_crear_persona(db_session):
    persona = Persona(
        tipo_persona="Física",
        nombre_razon_social="Juan Perez",
        identificacion="DNI-12345678"
    )
    db_session.add(persona)
    await db_session.commit()
    
    result = await db_session.execute(select(Persona).filter_by(identificacion="DNI-12345678"))
    saved_persona = result.scalars().first()
    
    assert saved_persona is not None
    assert saved_persona.nombre_razon_social == "Juan Perez"


@pytest.mark.asyncio
async def test_crear_expediente(db_session):
    workflow = Workflow(nombre="Compraventa")
    db_session.add(workflow)
    await db_session.flush()

    estado = Estado(id_workflow=workflow.id_workflow, nombre="Iniciado")
    db_session.add(estado)
    await db_session.flush()

    exp = Expediente(
        codigo_exp="EXP-2026-000001",
        id_workflow=workflow.id_workflow,
        id_estado_actual=estado.id_estado
    )
    db_session.add(exp)
    await db_session.commit()
    
    result = await db_session.execute(select(Expediente).filter_by(codigo_exp="EXP-2026-000001"))
    saved_exp = result.scalars().first()
    
    assert saved_exp is not None
    assert saved_exp.codigo_exp == "EXP-2026-000001"
