import pytest
from httpx import AsyncClient

@pytest.fixture
async def auth_client(async_client: AsyncClient):
    import uuid
    email = f"admin_{uuid.uuid4().hex[:6]}@example.com"
    
    user_data = {
        "nombre": "Admin User",
        "email": email,
        "password": "adminpassword",
        "rol": "ADMIN"
    }
    await async_client.post("/api/v1/auth/register", json=user_data)
    
    login_data = {
        "username": email,
        "password": "adminpassword"
    }
    response = await async_client.post("/api/v1/auth/login", data=login_data)
    token = response.json()["access_token"]
    
    async_client.headers.update({"Authorization": f"Bearer {token}"})
    return async_client, email

@pytest.mark.asyncio
async def test_read_users_me(auth_client, db_session):
    client, email = auth_client
    response = await client.get("/api/v1/usuarios/me")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["email"] == email
    assert data["rol"] == "ADMIN"

@pytest.mark.asyncio
async def test_read_usuarios_list(auth_client, db_session):
    client, email = auth_client
    response = await client.get("/api/v1/usuarios")
    assert response.status_code == 200, response.text
    data = response.json()
    assert "items" in data
    assert "pagination" in data
    assert len(data["items"]) >= 1

@pytest.mark.asyncio
async def test_update_usuario(auth_client, db_session):
    client, email = auth_client
    # Obtener el propio ID
    me_response = await client.get("/api/v1/usuarios/me")
    my_id = me_response.json()["id_usuario"]
    
    update_data = {
        "nombre": "Admin User Updated",
        "activo": False
    }
    response = await client.patch(f"/api/v1/usuarios/{my_id}", json=update_data)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["nombre"] == "Admin User Updated"
    assert data["activo"] is False
