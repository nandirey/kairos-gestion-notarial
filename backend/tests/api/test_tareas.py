import pytest
from httpx import AsyncClient
from uuid import uuid4
from app.models.operation import Workflow, Estado
from app.models.core import Expediente

@pytest.fixture
async def setup_test_data(db_session, setup_workflow):
    wf = setup_workflow
    
    estado = Estado(id_workflow=wf.id_workflow, nombre="ESTADO_TAREAS_API")
    db_session.add(estado)
    await db_session.flush()
    
    exp = Expediente(
        codigo_exp=f"EXP-API-{uuid4().hex[:6]}",
        id_workflow=wf.id_workflow,
        id_estado_actual=estado.id_estado
    )
    db_session.add(exp)
    await db_session.commit()
    
    return wf, estado, exp

@pytest.mark.asyncio
async def test_crear_y_obtener_tarea(async_client: AsyncClient, setup_test_data, db_session):
    wf, estado, expediente = setup_test_data

    # 1. Crear Tarea
    tarea_data = {
        "titulo": "Subir DNI",
        "descripcion": "Subir escaneo del DNI del comprador",
        "id_estado": str(estado.id_estado),
        "tipo_tarea": "documentacion",
        "prioridad": "Alta"
    }

    response = await async_client.post(f"/api/v1/expedientes/{expediente.id_expediente}/tareas", json=tarea_data)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["titulo"] == "Subir DNI"
    assert data["estado_tarea"] == "Pendiente"
    id_tarea = data["id_tarea"]

    # 2. Obtener Tarea
    response = await async_client.get(f"/api/v1/tareas/{id_tarea}")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["titulo"] == "Subir DNI"

    # 3. Listar Tareas del Expediente
    response = await async_client.get(f"/api/v1/expedientes/{expediente.id_expediente}/tareas")
    assert response.status_code == 200, response.text
    list_data = response.json()
    assert list_data["total"] >= 1
    assert any(t["id_tarea"] == id_tarea for t in list_data["items"])

@pytest.mark.asyncio
async def test_actualizar_estado_tarea(async_client: AsyncClient, setup_test_data, db_session):
    wf, estado, expediente = setup_test_data

    # Crear Tarea
    tarea_data = {
        "titulo": "Firma escritura",
        "descripcion": "Firma ante notario",
        "id_estado": str(estado.id_estado),
        "tipo_tarea": "firma"
    }
    response = await async_client.post(f"/api/v1/expedientes/{expediente.id_expediente}/tareas", json=tarea_data)
    id_tarea = response.json()["id_tarea"]

    # Actualizar Tarea a COMPLETADA
    update_data = {
        "estado_tarea": "Completada"
    }
    response = await async_client.patch(f"/api/v1/tareas/{id_tarea}", json=update_data)
    assert response.status_code == 200, response.text
    data = response.json()
    
    assert data["estado_tarea"] == "Completada"
    assert data["fecha_completada"] is not None
