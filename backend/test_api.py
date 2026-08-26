import asyncio
import httpx

async def test_auth():
    async with httpx.AsyncClient() as client:
        # Register
        data = {
            "nombre": "Test User",
            "email": "testuser3@example.com",
            "password": "password123"
        }
        res = await client.post("http://127.0.0.1:8000/api/v1/auth/register", json=data)
        print("Register:", res.status_code, res.text)

        # Login
        form_data = {
            "username": "admin",
            "password": "admin"
        }
        res = await client.post("http://127.0.0.1:8000/api/v1/auth/login", data=form_data)
        print("Login:", res.status_code, res.text)
        
        token = res.json().get("access_token")
        if token:
            res_me = await client.get("http://127.0.0.1:8000/api/v1/usuarios/me", headers={"Authorization": f"Bearer {token}"})
            print("Me:", res_me.status_code, res_me.text)

asyncio.run(test_auth())
