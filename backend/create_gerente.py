import asyncio
import sys
import uuid
sys.path.append('.')
from sqlalchemy import text
from sqlalchemy.future import select
from app.infrastructure.database.session import async_session_maker
from app.models.core import Usuario
from app.core.security import get_password_hash

async def create_gerente():
    async with async_session_maker() as session:
        # Check if gerente exists
        result = await session.execute(select(Usuario).filter(Usuario.email == "gerente@notarial.com"))
        user = result.scalars().first()
        
        if user:
            user.rol = "GERENTE"
            await session.commit()
            print("Usuario gerente actualizado.")
        else:
            gerente_user = Usuario(
                id_usuario=uuid.uuid4(),
                nombre="Gerente Test",
                email="gerente@notarial.com",
                hashed_password=get_password_hash("gerente123"),
                rol="GERENTE",
                activo=True
            )
            session.add(gerente_user)
            await session.commit()
            print("Usuario gerente creado -> Email: gerente@notarial.com | Password: gerente123")

if __name__ == "__main__":
    asyncio.run(create_gerente())
