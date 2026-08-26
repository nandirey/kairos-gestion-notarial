from fastapi import APIRouter, Depends, HTTPException, status, Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from uuid import UUID

from app.infrastructure.database.session import get_async_session
from app.models.operation import Workflow, Estado
from app.api.v1.schemas.workflow import (
    WorkflowDefinitionResponse, WorkflowCreate, WorkflowUpdate,
    EstadoResponse, EstadoCreate, EstadoUpdate,
    TransicionResponse, TransicionCreate, TransicionUpdate,
    PlantillaTareaResponse, PlantillaTareaCreate
)
from app.api.v1.schemas.common import PaginationParams, PaginatedResponse
from app.services.workflow_admin_service import WorkflowAdminService

router = APIRouter(prefix="/workflows", tags=["Workflows (Admin)"])

# =================
# Workflows
# =================
@router.get("/definiciones", response_model=PaginatedResponse[WorkflowDefinitionResponse])
async def list_workflows(
    pagination: PaginationParams = Depends(),
    session: AsyncSession = Depends(get_async_session)
):
    """Lista todos los workflows configurados en el sistema."""
    stmt = select(Workflow).offset(pagination.skip).limit(pagination.page_size)
    result = await session.execute(stmt)
    workflows = result.scalars().all()
    
    count_stmt = select(Workflow)
    count_result = await session.execute(count_stmt)
    total = len(count_result.scalars().all())
    
    import math
    total_pages = math.ceil(total / pagination.page_size) if total > 0 else 1
    return PaginatedResponse(
        items=workflows,
        pagination={"total_items": total, "page_size": pagination.page_size, "page": pagination.page, "total_pages": total_pages}
    )

@router.post("/definiciones", response_model=WorkflowDefinitionResponse)
async def create_workflow(
    data: WorkflowCreate,
    session: AsyncSession = Depends(get_async_session)
):
    """Crea una nueva definición de workflow."""
    return await WorkflowAdminService.create_workflow(session, data)

@router.put("/definiciones/{id_workflow}", response_model=WorkflowDefinitionResponse)
async def update_workflow(
    id_workflow: UUID = Path(...),
    data: WorkflowUpdate = None,
    session: AsyncSession = Depends(get_async_session)
):
    """Actualiza un workflow existente."""
    return await WorkflowAdminService.update_workflow(session, id_workflow, data)

@router.post("/definiciones/{id_workflow}/activar", response_model=WorkflowDefinitionResponse)
async def activar_workflow(
    id_workflow: UUID = Path(...),
    session: AsyncSession = Depends(get_async_session)
):
    """Activa un workflow."""
    return await WorkflowAdminService.activar_workflow(session, id_workflow)

# =================
# Estados
# =================
@router.post("/estados", response_model=EstadoResponse)
async def create_estado(
    data: EstadoCreate,
    session: AsyncSession = Depends(get_async_session)
):
    """Crea un nuevo estado para un workflow."""
    return await WorkflowAdminService.create_estado(session, data)

@router.get("/definiciones/{id_workflow}/estados", response_model=List[EstadoResponse])
async def list_estados_by_workflow(
    id_workflow: UUID,
    session: AsyncSession = Depends(get_async_session)
):
    """Obtiene la lista de estados configurados para un workflow específico."""
    stmt = select(Estado).filter_by(id_workflow=id_workflow)
    result = await session.execute(stmt)
    estados = result.scalars().all()
    
    if not estados:
        wf_stmt = select(Workflow).filter_by(id_workflow=id_workflow)
        wf_result = await session.execute(wf_stmt)
        if not wf_result.scalars().first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow no encontrado")
            
    return estados

# =================
# Transiciones / Reglas
# =================
@router.post("/reglas", response_model=TransicionResponse)
async def create_transicion(
    data: TransicionCreate,
    session: AsyncSession = Depends(get_async_session)
):
    """Crea una nueva regla de transición entre dos estados."""
    return await WorkflowAdminService.create_transicion(session, data)

@router.put("/reglas/{id_transicion}", response_model=TransicionResponse)
async def update_transicion(
    id_transicion: UUID = Path(...),
    data: TransicionUpdate = None,
    session: AsyncSession = Depends(get_async_session)
):
    """Actualiza las reglas de una transición."""
    return await WorkflowAdminService.update_transicion(session, id_transicion, data)

# =================
# Plantillas de Tareas
# =================
@router.post("/plantillas-tareas", response_model=PlantillaTareaResponse)
async def create_plantilla_tarea(
    data: PlantillaTareaCreate,
    session: AsyncSession = Depends(get_async_session)
):
    """Crea una nueva plantilla de tarea asociada a un estado."""
    return await WorkflowAdminService.create_plantilla_tarea(session, data)
