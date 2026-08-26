import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_register_user(async_client: AsyncClient, db_session):
    user_data = {
        "nombre": "Test User",
        "email": "testuser@example.com",
        "password": "strongpassword123",
        "rol": "ADMIN",
        "permisos": {"workflows": "all"}
    }
    
    response = await async_client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["email"] == "testuser@example.com"
    assert data["nombre"] == "Test User"
    assert data["rol"] == "ADMIN"
    assert "password" not in data
    assert "id_usuario" in data

@pytest.mark.asyncio
async def test_login_user(async_client: AsyncClient, db_session):
    # Ya creamos el usuario en la DB de test antes, si lo corremos de nuevo puede fallar por UNIQUE constraint
    # Entonces intentamos crearlo y capturamos error por si ya existe, pero la BD es en memoria para cada run,
    # aunque si corremos toda la suite, mejor crear uno unico.
    import uuid
    email = f"user_{uuid.uuid4().hex[:6]}@example.com"
    
    user_data = {
        "nombre": "Login User",
        "email": email,
        "password": "strongpassword123"
    }
    await async_client.post("/api/v1/auth/register", json=user_data)
    
    login_data = {
        "username": email,
        "password": "strongpassword123"
    }
    response = await async_client.post("/api/v1/auth/login", data=login_data)
    assert response.status_code == 200, response.text
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

@pytest.mark.asyncio
async def test_login_user_wrong_password(async_client: AsyncClient, db_session):
    import uuid
    email = f"user_{uuid.uuid4().hex[:6]}@example.com"
    
    user_data = {
        "nombre": "Login User",
        "email": email,
        "password": "strongpassword123"
    }
    await async_client.post("/api/v1/auth/register", json=user_data)
    
    login_data = {
        "username": email,
        "password": "wrongpassword"
    }
    response = await async_client.post("/api/v1/auth/login", data=login_data)
    assert response.status_code == 401
