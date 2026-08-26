import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from app.infrastructure.database.session import async_session_maker
from app.services.finance_service import FinanceService
from sqlalchemy import select
from app.models.core import Expediente, Usuario
from app.models.cliente import Cliente
import sys

async def main():
    async with async_session_maker() as session:
        # Get first expediente and user
        result = await session.execute(select(Expediente).where(Expediente.id_cliente.isnot(None)).limit(1))
        exp = result.scalar_one_or_none()
        
        result2 = await session.execute(select(Usuario).limit(1))
        user = result2.scalar_one_or_none()
        
        if not exp or not user:
            print("No exp or user")
            return
            
        result3 = await session.execute(select(Cliente).where(Cliente.id_cliente == exp.id_cliente))
        c = result3.scalar_one_or_none()
        print('Expediente client ID:', exp.id_cliente)
        print('Client exists:', c is not None)
        
        service = FinanceService(session)
        try:
            factura = await service.generar_factura(
                expediente_id=exp.id_expediente,
                usuario_id=user.id_usuario,
                valor_inmueble=1500000.0,
                ajuste_manual_ui=100000.0,
                razon_ajuste="Adelanto Varios"
            )
            print("Factura created:", factura.id_factura)
        except Exception as e:
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
