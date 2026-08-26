from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from app.api.deps import get_async_session, get_current_active_user
from app.models.core import Usuario
from app.services.workflow_definition_service import WorkflowDefinitionService
from app.schemas.workflow import (
    WorkflowDefinitionCreate,
    WorkflowDefinitionUpdate,
    WorkflowDefinitionResponse
)

router = APIRouter()

@router.post("/", response_model=WorkflowDefinitionResponse, status_code=201)
async def crear_workflow_definition(
    data: WorkflowDefinitionCreate,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Crea una nueva definición de workflow"""
    if current_user.rol not in ["ADMINISTRADOR", "GERENTE"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = WorkflowDefinitionService(db)
    return await service.crear(data, current_user.id_usuario)

@router.get("/", response_model=List[WorkflowDefinitionResponse])
async def listar_workflow_definitions(
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Lista todas las definiciones de workflow"""
    service = WorkflowDefinitionService(db)
    return await service.listar()

@router.get("/{definition_id}", response_model=WorkflowDefinitionResponse)
async def obtener_workflow_definition(
    definition_id: UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Obtiene una definición de workflow por ID"""
    service = WorkflowDefinitionService(db)
    definition = await service.obtener(definition_id)
    if not definition:
        raise HTTPException(status_code=404, detail="Workflow definition not found")
    return definition

@router.post("/{definition_id}/compile")
async def compilar_workflow(
    definition_id: UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: Usuario = Depends(get_current_active_user)
):
    """Compila una definición de workflow"""
    if current_user.rol not in ["ADMINISTRADOR", "GERENTE"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    service = WorkflowDefinitionService(db)
    result = await service.compilar(definition_id, current_user.id_usuario)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("errors", ["Compilation failed"]))
    return result
