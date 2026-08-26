import pytest
import uuid
import json
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.core import Expediente, Usuario
from app.models.documentation import TipoDocumento

from app.models.operation import Workflow, Estado

@pytest.fixture
async def setup_test_data(db_session: AsyncSession):
    # Crear Workflow
    workflow = Workflow(nombre="Flujo Compraventa")
    db_session.add(workflow)
    await db_session.commit()
    await db_session.refresh(workflow)

    # Crear Estado
    estado = Estado(id_workflow=workflow.id_workflow, nombre="Inicio")
    db_session.add(estado)
    await db_session.commit()
    await db_session.refresh(estado)

    # Crear Expediente
    expediente = Expediente(
        codigo_exp=f"EXP-DOC-{uuid.uuid4().hex[:6]}",
        id_workflow=workflow.id_workflow,
        id_estado_actual=estado.id_estado,
        datos_especificos={"precio": 200000},
        id_creador=uuid.uuid4(),
        id_responsable=uuid.uuid4()
    )
    db_session.add(expediente)
    
    # Crear TipoDocumento
    tipo_doc = TipoDocumento(nombre="DNI Comprador")
    db_session.add(tipo_doc)
    
    await db_session.commit()
    await db_session.refresh(expediente)
    await db_session.refresh(tipo_doc)
    
    return expediente, tipo_doc

@pytest.mark.asyncio
async def test_crear_documento(async_client: AsyncClient, setup_test_data, db_session: AsyncSession):
    expediente, tipo_doc = setup_test_data
    
    # Simular archivo
    file_content = b"Contenido de prueba"
    files = {'file': ('dni.pdf', file_content, 'application/pdf')}
    data = {
        'id_tipo_doc': str(tipo_doc.id_tipo_doc),
        'estado_validacion': 'Pendiente',
        'metadata_documento': json.dumps({"tipo": "DNI", "vencimiento": "2030-01-01"})
    }
    
    response = await async_client.post(
        f"/api/v1/expedientes/{expediente.id_expediente}/documentos",
        data=data,
        files=files
    )
    
    assert response.status_code == 200, response.text
    response_data = response.json()
    assert response_data["nombre_archivo"] == "dni.pdf"
    assert response_data["estado_validacion"] == "Pendiente"
    assert "versiones" in response_data
    assert len(response_data["versiones"]) == 1
    
    # La versión debería tener hash y size
    version = response_data["versiones"][0]
    assert version["size_bytes"] == len(file_content)
    assert version["numero_version"] == 1

@pytest.mark.asyncio
async def test_listar_documentos(async_client: AsyncClient, setup_test_data):
    expediente, _ = setup_test_data
    
    response = await async_client.get(f"/api/v1/expedientes/{expediente.id_expediente}/documentos")
    assert response.status_code == 200
    assert "items" in response.json()
