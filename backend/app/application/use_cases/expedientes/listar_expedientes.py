from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.api.v1.schemas.expediente import ExpedienteListItem
from app.api.v1.schemas.common import PaginatedResponse, Pagination
from app.infrastructure.repositories.expediente_repository import ExpedienteRepository
from app.models.core import Expediente

async def listar_expedientes_use_case(page: int, page_size: int, incluir_cancelados: bool, session: AsyncSession) -> PaginatedResponse[ExpedienteListItem]:
    exp_repo = ExpedienteRepository(session)
    skip = (page - 1) * page_size
    
    # Obtener el total de items (para el count)
    stmt_count = select(func.count(Expediente.id_expediente))
    if not incluir_cancelados:
        stmt_count = stmt_count.where(Expediente.activo == True)
        
    result_count = await session.execute(stmt_count)
    total_items = result_count.scalar() or 0
    
    # Obtener los items paginados
    stmt_items = select(Expediente).offset(skip).limit(page_size)
    if not incluir_cancelados:
        stmt_items = stmt_items.where(Expediente.activo == True)
        
    result_items = await session.execute(stmt_items)
    expedientes = result_items.scalars().all()
    
    items = [ExpedienteListItem.model_validate(e) for e in expedientes]
    
    total_pages = (total_items + page_size - 1) // page_size
    
    pagination = Pagination(
        page=page,
        page_size=page_size,
        total_items=total_items,
        total_pages=total_pages
    )
    
    return PaginatedResponse(items=items, pagination=pagination)
