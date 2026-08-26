import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.infrastructure.database.session import get_async_session
from app.models.operation import Workflow, Estado
from sqlalchemy import select



@pytest.mark.asyncio
async def test_crear_expediente_flujo_completo(async_client, setup_workflow, db_session):
    payload = {
        "tipo_tramite": "COMPRAVENTA",
        "codigo_exp": "EXP-2023-001",
        "datos_especificos": {"precio": 100000},
        "partes": []
    }
    
    # Act: Hacer el POST
    response = await async_client.post("/api/v1/expedientes/", json=payload)
    
    # Assert HTTP
    assert response.status_code == 201
    data = response.json()
    assert data["codigo_exp"] == "EXP-2023-001"
    assert data["id_workflow"] == str(setup_workflow.id_workflow)
    assert "id_estado_actual" in data
    
    id_expediente = data["id_expediente"]
    
    # Assert GET
    response_get = await async_client.get(f"/api/v1/expedientes/{id_expediente}")
    assert response_get.status_code == 200
    assert response_get.json()["codigo_exp"] == "EXP-2023-001"
    
    # Assert DB (Eventos y Auditoría)
    from app.models.governance import Auditoria
    from app.models.operation import Evento
    from uuid import UUID
    
    # Evento
    stmt = select(Evento).filter_by(id_expediente=UUID(id_expediente), tipo_evento="EXPEDIENTE_CREADO")
    result = await db_session.execute(stmt)
    evento = result.scalars().first()
    assert evento is not None
    assert evento.payload["codigo_exp"] == "EXP-2023-001"
    
    # Auditoria
    stmt2 = select(Auditoria).filter_by(accion="CREAR_EXPEDIENTE")
    result2 = await db_session.execute(stmt2)
    auditorias = result2.scalars().all()
    auditoria = next(
        (a for a in auditorias if a.contexto.get("id_entidad") == id_expediente),
        None,
    )
    assert auditoria is not None
    assert auditoria.contexto["id_entidad"] == id_expediente

@pytest.mark.asyncio
async def test_listar_expedientes(async_client, setup_workflow, db_session):
    # Crear un par de expedientes
    for i in range(2):
        payload = {
            "tipo_tramite": "COMPRAVENTA",
            "codigo_exp": f"EXP-LIST-2023-00{i}",
            "datos_especificos": {"precio": 100000},
            "partes": []
        }
        await async_client.post("/api/v1/expedientes/", json=payload)
        
    # Act: Listar
    response = await async_client.get("/api/v1/expedientes/")
    
    # Assert
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "pagination" in data
    assert data["pagination"]["total_items"] >= 2
    assert len(data["items"]) >= 2
    
    # Check pagination
    response_paged = await async_client.get("/api/v1/expedientes/?page=1&page_size=1")
    assert response_paged.status_code == 200
    data_paged = response_paged.json()
    assert len(data_paged["items"]) == 1

@pytest.mark.asyncio
async def test_transicionar_expediente(async_client, setup_workflow, db_session):
    import uuid
    # Create an initial expediente
    payload = {
        "tipo_tramite": "COMPRAVENTA",
        "codigo_exp": "EXP-TRANSICION-001",
        "datos_especificos": {"precio": 100000},
        "partes": []
    }
    response = await async_client.post("/api/v1/expedientes/", json=payload)
    data = response.json()
    id_expediente = data["id_expediente"]
    estado_original = data["id_estado_actual"]
    
    # Create a new destination state
    from app.models.operation import Estado
    nuevo_estado = Estado(id_workflow=setup_workflow.id_workflow, nombre="Revision")
    db_session.add(nuevo_estado)
    await db_session.commit()
    
    # Transition the expediente
    transicion_payload = {
        "id_nuevo_estado": str(nuevo_estado.id_estado),
        "usuario": "TestUser",
        "motivo": "Todo correcto",
        "observacion": "Aprobado para revisión",
        "accion": "APROBAR"
    }
    transicion_response = await async_client.post(f"/api/v1/expedientes/{id_expediente}/transicion", json=transicion_payload)
    
    assert transicion_response.status_code == 200
    trans_data = transicion_response.json()
    assert trans_data["id_estado_actual"] == str(nuevo_estado.id_estado)
    
    # Assert DB for Event Log and Auditoria
    from app.models.governance import Auditoria
    from app.models.operation import Evento
    from sqlalchemy import select
    
    # Check Event Log
    stmt_evento = select(Evento).filter_by(id_expediente=uuid.UUID(id_expediente), tipo_evento="TRANSICION_ESTADO")
    res_evento = await db_session.execute(stmt_evento)
    evento = res_evento.scalars().first()
    assert evento is not None
    assert evento.payload["accion"] == "APROBAR"
    assert evento.payload["estado_nuevo"] == str(nuevo_estado.id_estado)
    assert evento.payload["estado_anterior"] == estado_original
    
    # Check Auditoria
    stmt_aud = select(Auditoria).filter_by(accion="TRANSICION_ESTADO_APROBAR")
    res_aud = await db_session.execute(stmt_aud)
    auditoria = res_aud.scalars().first()
    assert auditoria is not None
    assert auditoria.contexto["id_entidad_afectada"] == id_expediente
