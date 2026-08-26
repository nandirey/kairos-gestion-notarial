import asyncio, httpx

async def main():
    async with httpx.AsyncClient() as client:
        data = {
            'nombre': 'Admin',
            'email': 'admin@notaria.com',
            'password': 'Admin123!'
        }
        res = await client.post('http://127.0.0.1:8000/api/v1/auth/register', json=data)
        print('Register result:', res.status_code, res.text)

if __name__ == "__main__":
    asyncio.run(main())
