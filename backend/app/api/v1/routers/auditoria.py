from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from uuid import UUID

from app.infrastructure.database.session import get_async_session
from app.models.governance import Auditoria
from app.models.operation import Evento
from app.api.v1.schemas.auditoria import AuditoriaResponse, EventoResponse
from app.api.v1.schemas.common import PaginationParams, PaginatedResponse

router = APIRouter(prefix="/auditoria", tags=["Auditoria y Event Log"])

@router.get("/logs", response_model=PaginatedResponse[AuditoriaResponse])
async def list_auditoria_logs(
    pagination: PaginationParams = Depends(),
    session: AsyncSession = Depends(get_async_session)
):
    """Obtiene el historial de auditoría global del sistema."""
    stmt = select(Auditoria).order_by(desc(Auditoria.fecha)).offset(pagination.skip).limit(pagination.page_size)
    result = await session.execute(stmt)
    logs = result.scalars().all()
    
    count_stmt = select(Auditoria)
    count_result = await session.execute(count_stmt)
    total = len(count_result.scalars().all())
    
    import math
    total_pages = math.ceil(total / pagination.page_size) if total > 0 else 1
    return PaginatedResponse(
        items=logs,
        pagination={"total_items": total, "page_size": pagination.page_size, "page": pagination.page, "total_pages": total_pages}
    )

@router.get("/expedientes/{id_expediente}/eventos", response_model=PaginatedResponse[EventoResponse])
async def list_eventos_expediente(
    id_expediente: UUID,
    pagination: PaginationParams = Depends(),
    session: AsyncSession = Depends(get_async_session)
):
    """Obtiene el Event Log inmutable para un expediente específico."""
    stmt = select(Evento).filter_by(id_expediente=id_expediente).order_by(desc(Evento.fecha_hora)).offset(pagination.skip).limit(pagination.page_size)
    result = await session.execute(stmt)
    eventos = result.scalars().all()
    
    count_stmt = select(Evento).filter_by(id_expediente=id_expediente)
    count_result = await session.execute(count_stmt)
    total = len(count_result.scalars().all())
    
    import math
    total_pages = math.ceil(total / pagination.page_size) if total > 0 else 1
    return PaginatedResponse(
        items=eventos,
        pagination={"total_items": total, "page_size": pagination.page_size, "page": pagination.page, "total_pages": total_pages}
    )
