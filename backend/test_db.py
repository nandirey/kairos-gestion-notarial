import asyncio
import sys
sys.path.append('.')
from app.infrastructure.database.session import async_session_maker
from sqlalchemy import text

async def test():
    async with async_session_maker() as session:
        res = await session.execute(text("SELECT nombre FROM workflows"))
        print('Workflows:', res.fetchall())
        
        res = await session.execute(text("SELECT nombre FROM estados"))
        print('Estados:', res.fetchall())

asyncio.run(test())
