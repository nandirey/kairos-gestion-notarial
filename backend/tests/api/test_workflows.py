import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_list_workflows(async_client: AsyncClient, setup_workflow):
    response = await async_client.get("/api/v1/workflows/")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "pagination" in data
    assert len(data["items"]) >= 1
    
    # Comprobar que el setup_workflow está en la lista
    nombres = [item["nombre"] for item in data["items"]]
    assert "COMPRAVENTA" in nombres

@pytest.mark.asyncio
async def test_list_estados_by_workflow(async_client: AsyncClient, setup_workflow):
    id_workflow = str(setup_workflow.id_workflow)
    response = await async_client.get(f"/api/v1/workflows/{id_workflow}/estados")
    assert response.status_code == 200
    estados = response.json()
    assert isinstance(estados, list)
    
    # Debería haber estados asociados porque el setup los crea
    assert len(estados) > 0
    nombres = [estado["nombre"] for estado in estados]
    assert "Iniciado" in nombres

@pytest.mark.asyncio
async def test_list_estados_invalid_workflow(async_client: AsyncClient):
    import uuid
    fake_id = str(uuid.uuid4())
    response = await async_client.get(f"/api/v1/workflows/{fake_id}/estados")
    assert response.status_code == 404
