import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.services.reportes_service import ReportesService
from app.schemas.reportes import ReporteFilter
from datetime import date
from app.core.config import settings

async def test():
    engine = create_async_engine(settings.SQLALCHEMY_DATABASE_URI, echo=True)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        service = ReportesService(session)
        filtros = ReporteFilter(
            fecha_inicio=date(2026, 8, 1),
            fecha_fin=date(2026, 8, 23)
        )
        try:
            res = await service.get_productividad(filtros)
            print("SUCCESS")
        except Exception as e:
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
