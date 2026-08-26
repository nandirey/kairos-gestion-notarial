import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.infrastructure.database.session import async_session_maker
from sqlalchemy import text

async def run_migration():
    async with async_session_maker() as session:
        # SQL for migrating existing Expedientes
        sql = """
        WITH default_protocolos AS (
            SELECT 
                e.id_expediente,
                p.id_protocolo,
                p.version
            FROM expedientes e
            JOIN workflows w ON e.id_workflow = w.id_workflow
            JOIN catalogo_aranceles ca ON w.nombre = ca.tipo_tramite
            JOIN protocolos p ON p.id_arancel = ca.id_arancel
            WHERE p.version = 1 AND p.activo = true
        )
        UPDATE expedientes 
        SET id_protocolo = dp.id_protocolo,
            version_protocolo = dp.version
        FROM default_protocolos dp
        WHERE expedientes.id_expediente = dp.id_expediente
        AND expedientes.id_protocolo IS NULL;
        """
        
        await session.execute(text(sql))
        await session.commit()
        print("Migración de expedientes a protocolos completada.")

if __name__ == "__main__":
    asyncio.run(run_migration())
