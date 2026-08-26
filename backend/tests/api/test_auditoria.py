import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_list_auditoria_logs(async_client: AsyncClient, db_session):
    # First create an action that logs an auditoria event
    from app.models.governance import Auditoria
    
    auditoria = Auditoria(
        accion="TEST_ACTION",
        contexto={"test": True}
    )
    db_session.add(auditoria)
    await db_session.commit()
    
    response = await async_client.get("/api/v1/auditoria/logs")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 1
    
    acciones = [item["accion"] for item in data["items"]]
    assert "TEST_ACTION" in acciones

@pytest.mark.asyncio
async def test_list_eventos_expediente(async_client: AsyncClient, setup_workflow, db_session):
    # Create an initial expediente
    payload = {
        "tipo_tramite": "COMPRAVENTA",
        "codigo_exp": "EXP-EVENT-001",
        "datos_especificos": {"precio": 200000},
        "partes": []
    }
    response = await async_client.post("/api/v1/expedientes/", json=payload)
    data = response.json()
    id_expediente = data["id_expediente"]
    
    # After creation, there should be an event "EXPEDIENTE_CREADO"
    events_resp = await async_client.get(f"/api/v1/auditoria/expedientes/{id_expediente}/eventos")
    assert events_resp.status_code == 200
    events_data = events_resp.json()
    
    assert "items" in events_data
    assert len(events_data["items"]) >= 1
    
    tipos_eventos = [item["tipo_evento"] for item in events_data["items"]]
    assert "EXPEDIENTE_CREADO" in tipos_eventos
