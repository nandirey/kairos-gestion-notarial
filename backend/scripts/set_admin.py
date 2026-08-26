import asyncio
import sys
import os

# Add backend to path so we can import app modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.infrastructure.database.session import async_session_maker
from app.models.core import Usuario
from sqlalchemy.future import select

async def make_admin():
    async with async_session_maker() as session:
        # Busca el primer usuario o el usuario 'admin' / el de prueba
        result = await session.execute(select(Usuario))
        usuarios = result.scalars().all()
        
        if not usuarios:
            print("No hay usuarios en la base de datos.")
            return

        # Si hay un usuario específico al que quieras dar admin, ajusta aquí.
        # Por defecto, actualizamos el primer usuario que encontremos, 
        # o el que se llame 'admin'
        target_user = None
        for u in usuarios:
            if u.email == 'admin@admin.com' or u.nombre == 'admin' or 'admin' in u.email.lower():
                target_user = u
                break
        
        if not target_user:
            target_user = usuarios[0] # Tomamos el primero por defecto

        target_user.rol = 'ADMINISTRADOR'
        target_user.permisos = {
            "configuracion": ["admin", "read", "write", "delete"],
            "usuarios": ["admin", "read", "write", "delete"]
        }
        
        await session.commit()
        print(f"✅ ¡Éxito! El usuario '{target_user.email}' ({target_user.nombre} {target_user.apellido}) ahora tiene rol de ADMINISTRADOR.")

if __name__ == "__main__":
    asyncio.run(make_admin())
