import asyncio
import sys
import uuid
sys.path.append('.')
from sqlalchemy import text
from app.infrastructure.database.session import async_session_maker
from app.models.core import Usuario
from app.core.security import get_password_hash

async def reset_users():
    async with async_session_maker() as session:
        # Delete all users
        await session.execute(text("DELETE FROM usuarios"))
        await session.commit()
        
        # Create admin user
        admin_user = Usuario(
            id_usuario=uuid.uuid4(),
            nombre="admin",
            email="admin@kairos.com",
            hashed_password=get_password_hash("admin"),
            rol="ADMIN",
            activo=True
        )
        session.add(admin_user)
        await session.commit()
        print("Base de datos de usuarios reseteada.")
        print("Usuario creado -> Email/Usuario: admin | Password: admin")

asyncio.run(reset_users())
