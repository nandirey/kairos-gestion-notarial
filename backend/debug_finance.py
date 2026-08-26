import asyncio
import sys
import os

sys.path.append(r'c:\Users\fhugo\OneDrive\Escritorio\Plataforma de Gestion Notarial\MVP_Workspace\backend')

from app.services.finance_service import FinanceService
from app.infrastructure.database.session import async_session_maker

async def main():
    async with async_session_maker() as db:
        try:
            service = FinanceService(db)
            res = await service.obtener_metricas_financieras('month')
            print("OK:", res)
        except Exception as e:
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(main())
